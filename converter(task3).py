import toml
import struct

class RonDeserializer:
    def __init__(self):
        self.tokens = []
        self.current = 0

    def tokenize(self, text):
        tokens = []
        i = 0
        n = len(text)
        while i < n:
            if text[i] in ' \t\n':
                i += 1
                continue
            if text[i] in '(),:[]{}':
                tokens.append(('PUNCT', text[i]))
                i += 1
                continue
            if text[i] == '"':
                j = i + 1
                while j < n and text[j] != '"':
                    if text[j] == '\\':
                        j += 1
                    j += 1
                if j < n:
                    tokens.append(('STR', text[i+1:j]))
                    i = j + 1
                else:
                    i = n
                continue
            if text[i].isalpha() or text[i] == '_':
                j = i
                while j < n and (text[j].isalnum() or text[j] == '_'):
                    j += 1
                tokens.append(('ID', text[i:j]))
                i = j
                continue
            if text[i].isdigit() or (text[i] == '-' and i+1 < n and text[i+1].isdigit()):
                j = i
                if text[j] == '-':
                    j += 1
                while j < n and text[j].isdigit():
                    j += 1
                if j < n and text[j] == '.':
                    j += 1
                    while j < n and text[j].isdigit():
                        j += 1
                val = text[i:j]
                try:
                    if '.' in val:
                        tokens.append(('NUM', float(val)))
                    else:
                        tokens.append(('NUM', int(val)))
                except:
                    tokens.append(('STR', val))
                i = j
                continue
            i += 1
        return tokens

    def expect(self, typ, val=None):
        if self.current >= len(self.tokens):
            return False
        tok = self.tokens[self.current]
        if tok[0] != typ:
            return False
        if val is not None and tok[1] != val:
            return False
        self.current += 1
        return True

    def parse_val(self):
        if self.expect('STR'):
            return self.tokens[self.current-1][1]
        if self.expect('NUM'):
            return self.tokens[self.current-1][1]
        if self.expect('ID'):
            id_val = self.tokens[self.current-1][1]
            if id_val == 'true':
                return True
            if id_val == 'false':
                return False
            if id_val in ('null', 'None'):
                return None
            return id_val
        if self.expect('PUNCT', '['):
            return self.parse_arr()
        if self.expect('PUNCT', '('):
            return self.parse_tup()
        if self.expect('PUNCT', '{'):
            return self.parse_dict()
        return None

    def parse_arr(self):
        arr = []
        while not self.expect('PUNCT', ']'):
            val = self.parse_val()
            if val is not None:
                arr.append(val)
            self.expect('PUNCT', ',')
        return arr

    def parse_dict(self):
        res = {}
        while not self.expect('PUNCT', '}'):
            key = None
            if self.expect('STR'):
                key = self.tokens[self.current-1][1]
            elif self.expect('ID'):
                key = self.tokens[self.current-1][1]
            if key is not None and self.expect('PUNCT', ':'):
                val = self.parse_val()
                res[key] = val
            self.expect('PUNCT', ',')
        return res

    def parse_tup(self):
        res = {}
        while not self.expect('PUNCT', ')'):
            if self.expect('ID'):
                key = self.tokens[self.current-1][1]
                if self.expect('PUNCT', ':'):
                    val = self.parse_val()
                    res[key] = val
            self.expect('PUNCT', ',')
        return res

    def parse_lecture(self):
        if not self.expect('ID', 'Lecture'):
            return None
        if not self.expect('PUNCT', '('):
            return None
        lect = {}
        while not self.expect('PUNCT', ')'):
            if self.expect('ID'):
                key = self.tokens[self.current-1][1]
                if self.expect('PUNCT', ':'):
                    if key == 'location' and self.current < len(self.tokens):
                        if self.tokens[self.current][0] == 'ID' and self.tokens[self.current][1] == 'Location':
                            val = self.parse_location()
                        else:
                            val = self.parse_val()
                    else:
                        val = self.parse_val()
                    lect[key] = val
            self.expect('PUNCT', ',')
        return lect

    def parse_location(self):
        if not self.expect('ID', 'Location'):
            return None
        if not self.expect('PUNCT', '('):
            return None
        loc = {}
        while not self.expect('PUNCT', ')'):
            if self.expect('ID'):
                key = self.tokens[self.current-1][1]
                if self.expect('PUNCT', ':'):
                    val = self.parse_val()
                    loc[key] = val
            self.expect('PUNCT', ',')
        return loc

    def parse_group(self):
        if not self.expect('ID', 'Group'):
            return None
        if not self.expect('PUNCT', '('):
            return None
        grp = {}
        while not self.expect('PUNCT', ')'):
            if self.expect('ID'):
                key = self.tokens[self.current-1][1]
                if self.expect('PUNCT', ':'):
                    val = self.parse_val()
                    grp[key] = val
            self.expect('PUNCT', ',')
        return grp

    def parse_schedule(self):
        if not self.expect('ID', 'Schedule'):
            return None
        if not self.expect('PUNCT', '('):
            return None
        sched = {'lectures': [], 'groups': []}
        while not self.expect('PUNCT', ')'):
            if self.expect('ID'):
                key = self.tokens[self.current-1][1]
                if self.expect('PUNCT', ':'):
                    if self.expect('PUNCT', '['):
                        if key == 'lectures':
                            while not self.expect('PUNCT', ']'):
                                lect = self.parse_lecture()
                                if lect:
                                    sched['lectures'].append(lect)
                                self.expect('PUNCT', ',')
                        elif key == 'groups':
                            while not self.expect('PUNCT', ']'):
                                grp = self.parse_group()
                                if grp:
                                    sched['groups'].append(grp)
                                self.expect('PUNCT', ',')
            self.expect('PUNCT', ',')
        return sched

    def deserialize(self, text):
        self.tokens = self.tokenize(text)
        self.current = 0
        return self.parse_schedule() or {}

class BinarySerializer:
    T_NULL = 0
    T_DICT = 1
    T_LIST = 2
    T_STR = 3
    T_INT = 4
    T_FLOAT = 5
    T_BOOL = 6

    @staticmethod
    def to_binary(data):
        result = bytearray()
        def ser(item):
            if item is None:
                result.append(BinarySerializer.T_NULL)
            elif isinstance(item, dict):
                result.append(BinarySerializer.T_DICT)
                result.extend(struct.pack('>I', len(item)))
                for k, v in item.items():
                    ser(k)
                    ser(v)
            elif isinstance(item, list):
                result.append(BinarySerializer.T_LIST)
                result.extend(struct.pack('>I', len(item)))
                for e in item:
                    ser(e)
            elif isinstance(item, str):
                result.append(BinarySerializer.T_STR)
                enc = item.encode('utf-8')
                result.extend(struct.pack('>I', len(enc)))
                result.extend(enc)
            elif isinstance(item, int):
                result.append(BinarySerializer.T_INT)
                result.extend(struct.pack('>i', item))
            elif isinstance(item, float):
                result.append(BinarySerializer.T_FLOAT)
                result.extend(struct.pack('>d', item))
            elif isinstance(item, bool):
                result.append(BinarySerializer.T_BOOL)
                result.append(1 if item else 0)
            else:
                result.append(BinarySerializer.T_STR)
                enc = str(item).encode('utf-8')
                result.extend(struct.pack('>I', len(enc)))
                result.extend(enc)
        ser(data)
        return bytes(result)

    @staticmethod
    def from_binary(bin_data):
        pos = 0
        def read_uint():
            nonlocal pos
            val = struct.unpack_from('>I', bin_data, pos)[0]
            pos += 4
            return val
        def read_int():
            nonlocal pos
            val = struct.unpack_from('>i', bin_data, pos)[0]
            pos += 4
            return val
        def read_double():
            nonlocal pos
            val = struct.unpack_from('>d', bin_data, pos)[0]
            pos += 8
            return val
        def read_byte():
            nonlocal pos
            val = bin_data[pos]
            pos += 1
            return val
        def deser():
            nonlocal pos
            if pos >= len(bin_data):
                return None
            typ = read_byte()
            if typ == BinarySerializer.T_NULL:
                return None
            elif typ == BinarySerializer.T_DICT:
                length = read_uint()
                res = {}
                for _ in range(length):
                    k = deser()
                    v = deser()
                    if k is not None:
                        res[k] = v
                return res
            elif typ == BinarySerializer.T_LIST:
                length = read_uint()
                res = []
                for _ in range(length):
                    res.append(deser())
                return res
            elif typ == BinarySerializer.T_STR:
                length = read_uint()
                val = bin_data[pos:pos+length].decode('utf-8')
                pos += length
                return val
            elif typ == BinarySerializer.T_INT:
                return read_int()
            elif typ == BinarySerializer.T_FLOAT:
                return read_double()
            elif typ == BinarySerializer.T_BOOL:
                return bool(read_byte())
            return None
        return deser()

def task2():
    with open("schedule.ron", "r", encoding="utf-8") as f:
        ron = f.read()
    parser = RonDeserializer()
    data = parser.deserialize(ron)
    binary = BinarySerializer.to_binary(data)
    restored = BinarySerializer.from_binary(binary)
    toml_str = toml.dumps(restored)
    with open("schedule_libs.toml", "w", encoding="utf-8") as f:
        f.write(toml_str)
    print("Сравнение:")
    print(f"Данные одинаковы: {data == restored}")
    print(f"Лекций: {len(data.get('lectures', []))}")
    print(f"Групп: {len(data.get('groups', []))}")
    print(f"TOML сохранен в schedule_libs.toml")

if __name__ == "__main__":
    task2()