import time


def crc8(data):
    crc = 0xff
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x31) & 255 if crc & 0x80 else (crc << 1) & 255
    return crc


class SHT31:
    def __init__(self, i2c, address=0x44):
        self.i2c = i2c
        self.address = address

    def read(self):
        self.i2c.writeto(self.address, b"\x24\x00")
        time.sleep_ms(20)
        data = self.i2c.readfrom(self.address, 6)
        if crc8(data[:2]) != data[2] or crc8(data[3:5]) != data[5]:
            raise OSError("SHT31 CRC")
        raw_t = (data[0] << 8) | data[1]
        raw_h = (data[3] << 8) | data[4]
        return (-45 + 175 * raw_t / 65535) * 1.8 + 32, 100 * raw_h / 65535

