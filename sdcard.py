# sdcard.py - Driver robusto SDHC/SDXC para Raspberry Pi Pico (MicroPython)
# Recibe el pin CS ya configurado desde el código principal

import machine
import time

_CMD_TIMEOUT   = 255
_BLOCK_TIMEOUT = 2_000_000

_R1_IDLE         = const(0x01)
_TOKEN_CMD25     = const(0xFC)
_TOKEN_STOP_TRAN = const(0xFD)
_TOKEN_DATA      = const(0xFE)


class SDCard:
    def __init__(self, spi, cs, baudrate=1_000_000):
        self.spi = spi
        self.cs  = cs        # Pin ya configurado externamente con pull-up
        self.cs(1)

        self._buf    = bytearray(1)
        self._cmdbuf = bytearray(6)
        self._ff     = bytearray(512)
        for i in range(512):
            self._ff[i] = 0xFF
        self._ffmv = memoryview(self._ff)

        # Wake-up: CS alto, >=80 pulsos de clock
        time.sleep_ms(100)
        self.spi.write(self._ffmv[:10])
        time.sleep_ms(10)

        # CMD0: hasta 20 intentos
        for _ in range(20):
            r = self._cmd(0, 0, 0x95)
            if r == _R1_IDLE:
                break
            time.sleep_ms(30)
        else:
            raise OSError("CMD0 sin respuesta")

        # CMD8: detectar SDHC
        time.sleep_ms(5)
        r = self._cmd(8, 0x1AA, 0x87, extra=4)
        self._sdhc = (r == _R1_IDLE)
        hcs = 0x40000000 if self._sdhc else 0

        # ACMD41: hasta 10 segundos
        deadline = time.ticks_ms() + 10_000
        while True:
            time.sleep_ms(10)
            self._cmd(55, 0)
            time.sleep_ms(5)
            r = self._cmd(41, hcs)
            if r == 0:
                break
            if time.ticks_diff(time.ticks_ms(), deadline) > 0:
                raise OSError("ACMD41 timeout")

        if self._sdhc:
            time.sleep_ms(5)
            self._cmd(58, 0, extra=4)

        time.sleep_ms(5)
        self._cmd(16, 512)

        self.cs(1)
        self.spi.write(self._ffmv[:1])
        time.sleep_ms(10)
        self.spi.init(baudrate=baudrate)

    def _cmd(self, cmd, arg, crc=0xFF, extra=0, release=True):
        self.cs(0)
        self._cmdbuf[0] = 0x40 | cmd
        self._cmdbuf[1] = (arg >> 24) & 0xFF
        self._cmdbuf[2] = (arg >> 16) & 0xFF
        self._cmdbuf[3] = (arg >>  8) & 0xFF
        self._cmdbuf[4] =  arg        & 0xFF
        self._cmdbuf[5] = crc
        self.spi.write(self._cmdbuf)
        self.spi.readinto(self._buf, 0xFF)
        r = 0xFF
        for _ in range(_CMD_TIMEOUT):
            self.spi.readinto(self._buf, 0xFF)
            r = self._buf[0]
            if not (r & 0x80):
                break
        for _ in range(extra):
            self.spi.readinto(self._buf, 0xFF)
        if release:
            self.cs(1)
            self.spi.write(self._ffmv[:1])
        return r

    def _wait_ready(self):
        for _ in range(100000):
            self.spi.readinto(self._buf, 0xFF)
            if self._buf[0] == 0xFF:
                return
        raise OSError("SD busy timeout")

    def _wait_token(self):
        start = time.ticks_us()
        for _ in range(20000):
            self.spi.readinto(self._buf, 0xFF)
            if self._buf[0] != 0x00:
                break
            time.sleep_us(50)
        while True:
            self.spi.readinto(self._buf, 0xFF)
            b = self._buf[0]
            if b == _TOKEN_DATA:
                return
            if b not in (0xFF, 0x00):
                raise OSError("bad token: 0x{:02X}".format(b))
            if time.ticks_diff(time.ticks_us(), start) > _BLOCK_TIMEOUT:
                raise OSError("timeout token")

    def _read_block(self, buf):
        self.cs(0)
        self._wait_token()
        self.spi.readinto(buf)
        self.spi.write(self._ffmv[:2])
        self.cs(1)
        self.spi.write(self._ffmv[:1])

    def _write_block(self, token, buf):
        self.cs(0)
        self._wait_ready()
        self.spi.read(1, token)
        self.spi.write(buf)
        self.spi.write(self._ffmv[:2])
        self.spi.readinto(self._buf, 0xFF)
        if (self._buf[0] & 0x1F) != 0x05:
            self.cs(1)
            raise OSError("write error: 0x{:02X}".format(self._buf[0]))
        self._wait_ready()
        self.cs(1)
        self.spi.write(self._ffmv[:1])

    def _addr(self, n):
        return n if self._sdhc else n * 512

    def readblocks(self, block_num, buf):
        nblocks = len(buf) // 512
        assert nblocks and not len(buf) % 512
        mv = memoryview(buf)
        if nblocks == 1:
            if self._cmd(17, self._addr(block_num), release=False) != 0:
                self.cs(1); raise OSError("CMD17 falló")
            self._read_block(mv)
        else:
            if self._cmd(18, self._addr(block_num), release=False) != 0:
                self.cs(1); raise OSError("CMD18 falló")
            for i in range(nblocks):
                self._read_block(mv[i*512:(i+1)*512])
            self._cmd(12, 0)

    def writeblocks(self, block_num, buf):
        nblocks, rem = divmod(len(buf), 512)
        assert nblocks and not rem
        mv = memoryview(buf)
        if nblocks == 1:
            if self._cmd(24, self._addr(block_num), release=False) != 0:
                self.cs(1); raise OSError("CMD24 falló")
            self._write_block(_TOKEN_DATA, mv)
        else:
            if self._cmd(25, self._addr(block_num), release=False) != 0:
                self.cs(1); raise OSError("CMD25 falló")
            for i in range(nblocks):
                self._write_block(_TOKEN_CMD25, mv[i*512:(i+1)*512])
            self.cs(0)
            self.spi.read(1, _TOKEN_STOP_TRAN)
            self._wait_ready()
            self.cs(1)
            self.spi.write(self._ffmv[:1])

    def ioctl(self, op, arg):
        if op == 4:
            return self._get_sectors()
        if op == 5:
            return 512

    def _get_sectors(self):
        time.sleep_ms(5)
        if self._cmd(9, 0, release=False) != 0:
            self.cs(1)
            raise OSError("CMD9 falló")
        csd = bytearray(16)
        start = time.ticks_us()
        for _ in range(20000):
            self.spi.readinto(self._buf, 0xFF)
            if self._buf[0] != 0x00:
                break
            time.sleep_us(50)
        while True:
            self.spi.readinto(self._buf, 0xFF)
            b = self._buf[0]
            if b == _TOKEN_DATA:
                break
            if b not in (0xFF, 0x00):
                self.cs(1)
                raise OSError("CSD token error: 0x{:02X}".format(b))
            if time.ticks_diff(time.ticks_us(), start) > 3_000_000:
                self.cs(1)
                raise OSError("timeout CSD")
        self.spi.readinto(csd)
        self.spi.write(self._ffmv[:2])
        self.cs(1)
        self.spi.write(self._ffmv[:1])

        if (csd[0] >> 6) == 1:
            c_size = ((csd[7] & 0x3F) << 16) | (csd[8] << 8) | csd[9]
            return (c_size + 1) * 1024
        else:
            c_size      = ((csd[6] & 3) << 10) | (csd[7] << 2) | (csd[8] >> 6)
            c_size_mult = ((csd[9] & 3) << 1) | (csd[10] >> 7)
            bl_len      = csd[5] & 0xF
            return (c_size + 1) * (1 << (c_size_mult + 2)) * (1 << bl_len) // 512
