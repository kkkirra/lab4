import time
import statistics
import struct
import toml

class RonDeserializer:
    def __init__(self):
        self.tokens = []
        self.current_token = 0

    def tokenize(self, text):
        tokens = []
        i = 0
        n = len(text)
        while i < n:
            if text[i] in ' \t\n':
                i += 1
                continue
            if text[i] in '(),:[]':
                tokens.append(('PUNCTUATION', text[i]))
                i += 1
                continue
            if text[i] == '"':
                j = i + 1
                while j < n and text[j] != '"':
                    j += 1
                if j < n:
                    tokens.append(('STRING', text[i + 1:j]))
                    i = j + 1
                else:
                    i = j
                continue
            if text[i].isalpha() or text[i] == '_':
                j = i
                while j < n and (text[j].isalnum() or text[j] in '_'):
                    j += 1
                value = text[i:j]
                tokens.append(('IDENTIFIER', value))
                i = j
                continue
            if text[i].isdigit():
                j = i
                while j < n and text[j].isdigit():
                    j += 1
                tokens.append(('NUMBER', int(text[i:j])))
                i = j
                continue
            i += 1
        return tokens

    def expect(self, token_type, value=None):
        if self.current_token >= len(self.tokens):
            return False
        token = self.tokens[self.current_token]
        if token[0] == token_type:
            if value is None or token[1] == value:
                self.current_token += 1
                return True
        return False

    def parse_value(self):
        if self.expect('STRING'):
            return self.tokens[self.current_token - 1][1]
        elif self.expect('NUMBER'):
            return self.tokens[self.current_token - 1][1]
        elif self.expect('IDENTIFIER'):
            value = self.tokens[self.current_token - 1][1]
            if value == 'true':
                return True
            elif value == 'false':
                return False
            return value
        elif self.expect('PUNCTUATION', '['):
            return self.parse_array()
        elif self.expect('PUNCTUATION', '('):
            return self.parse_tuple()
        return None

    def parse_array(self):
        array = []
        while not self.expect('PUNCTUATION', ']'):
            value = self.parse_value()
            if value is not None:
                array.append(value)
            self.expect('PUNCTUATION', ',')
        return array

    def parse_tuple(self):
        tuple_data = {}
        while not self.expect('PUNCTUATION', ')'):
            if self.expect('IDENTIFIER'):
                key = self.tokens[self.current_token - 1][1]
                if self.expect('PUNCTUATION', ':'):
                    value = self.parse_value()
                    tuple_data[key] = value
            self.expect('PUNCTUATION', ',')
        return tuple_data

    def parse_lecture(self):
        if not self.expect('IDENTIFIER', 'Lecture'):
            return None
        if not self.expect('PUNCTUATION', '('):
            return None
        lecture = {}
        while not self.expect('PUNCTUATION', ')'):
            if self.expect('IDENTIFIER'):
                key = self.tokens[self.current_token - 1][1]
                if self.expect('PUNCTUATION', ':'):
                    if key == 'location' and self.current_token < len(self.tokens) and self.tokens[self.current_token][
                        1] == 'Location':
                        value = self.parse_location()
                    else:
                        value = self.parse_value()
                    lecture[key] = value
            self.expect('PUNCTUATION', ',')
        return lecture

    def parse_location(self):
        if not self.expect('IDENTIFIER', 'Location'):
            return None
        if not self.expect('PUNCTUATION', '('):
            return None
        location = {}
        while not self.expect('PUNCTUATION', ')'):
            if self.expect('IDENTIFIER'):
                key = self.tokens[self.current_token - 1][1]
                if self.expect('PUNCTUATION', ':'):
                    value = self.parse_value()
                    location[key] = value
            self.expect('PUNCTUATION', ',')
        return location

    def parse_group(self):
        if not self.expect('IDENTIFIER', 'Group'):
            return None
        if not self.expect('PUNCTUATION', '('):
            return None
        group = {}
        while not self.expect('PUNCTUATION', ')'):
            if self.expect('IDENTIFIER'):
                key = self.tokens[self.current_token - 1][1]
                if self.expect('PUNCTUATION', ':'):
                    value = self.parse_value()
                    group[key] = value
            self.expect('PUNCTUATION', ',')
        return group

    def parse_schedule(self):
        if not self.expect('IDENTIFIER', 'Schedule'):
            return None
        if not self.expect('PUNCTUATION', '('):
            return None
        schedule = {'lectures': [], 'groups': []}
        while not self.expect('PUNCTUATION', ')'):
            if self.expect('IDENTIFIER'):
                key = self.tokens[self.current_token - 1][1]
                if self.expect('PUNCTUATION', ':'):
                    if self.expect('PUNCTUATION', '['):
                        if key == 'lectures':
                            while not self.expect('PUNCTUATION', ']'):
                                lecture = self.parse_lecture()
                                if lecture:
                                    schedule['lectures'].append(lecture)
                                self.expect('PUNCTUATION', ',')
                        elif key == 'groups':
                            while not self.expect('PUNCTUATION', ']'):
                                group = self.parse_group()
                                if group:
                                    schedule['groups'].append(group)
                                self.expect('PUNCTUATION', ',')
            self.expect('PUNCTUATION', ',')
        return schedule

    def deserialize(self, text):
        self.tokens = self.tokenize(text)
        self.current_token = 0
        return self.parse_schedule()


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
                val = bin_data[pos:pos + length].decode('utf-8')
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


class TomlSerializerCustom:
    def __init__(self):
        self.output = []

    def serialize_value(self, value):
        if isinstance(value, str):
            return f'"{value}"'
        elif isinstance(value, (int, float)):
            return str(value)
        elif isinstance(value, bool):
            return "true" if value else "false"
        elif isinstance(value, list):
            return self.serialize_array(value)
        else:
            return str(value)

    def serialize_array(self, array):
        if not array:
            return "[]"
        result = "["
        for i, item in enumerate(array):
            if i > 0:
                result += ", "
            result += self.serialize_value(item)
        result += "]"
        return result

    def serialize_lecture(self, lecture_data):
        self.output.append("[[lectures]]")
        for key, value in lecture_data.items():
            if key == 'time' and isinstance(value, dict):
                self.output.append(f'time_start = "{value.get("start", "")}"')
                self.output.append(f'time_end = "{value.get("end", "")}"')
            elif key == 'schedule' and isinstance(value, dict):
                weeks = value.get('weeks', [])
                if weeks:
                    self.output.append(f'weeks = {self.serialize_array(weeks)}')
            elif key == 'location' and isinstance(value, dict):
                self.output.append(f'address = "{value.get("address", "")}"')
                if value.get("specific"):
                    self.output.append(f'specific = "{value.get("specific", "")}"')
            elif key == 'groups' and isinstance(value, list):
                self.output.append(f'groups = {self.serialize_array(value)}')
            elif key not in ['time', 'schedule', 'location']:
                self.output.append(f'{key} = {self.serialize_value(value)}')
        self.output.append("")

    def serialize_group(self, group_data):
        self.output.append("[[groups]]")
        for key, value in group_data.items():
            self.output.append(f'{key} = {self.serialize_value(value)}')
        self.output.append("")

    def serialize(self, binary_data):
        self.output = []
        self.output.append("# Расписание занятий")
        self.output.append("")
        self.output.append("# Лекции и лабораторные занятия")
        for lecture in binary_data.get('lectures', []):
            self.serialize_lecture(lecture)
        self.output.append("# Группы")
        for group in binary_data.get('groups', []):
            self.serialize_group(group)
        return "\n".join(self.output)


class XmlSerializer:
    def __init__(self):
        self.output = []
        self.indent_level = 0

    def add_indent(self):
        return "  " * self.indent_level

    def escape_xml(self, text):
        if not isinstance(text, str):
            text = str(text)
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'",
                                                                                                                   '&apos;')

    def serialize_value(self, value):
        if isinstance(value, str):
            return self.escape_xml(value)
        elif isinstance(value, (int, float, bool)):
            return str(value).lower() if isinstance(value, bool) else str(value)
        else:
            return self.escape_xml(str(value))

    def serialize_lecture(self, lecture_data):
        self.output.append(f"{self.add_indent()}<lecture>")
        self.indent_level += 1
        for key, value in lecture_data.items():
            if key == 'time' and isinstance(value, dict):
                self.output.append(f"{self.add_indent()}<time>")
                self.indent_level += 1
                self.output.append(f"{self.add_indent()}<start>{self.serialize_value(value.get('start', ''))}</start>")
                self.output.append(f"{self.add_indent()}<end>{self.serialize_value(value.get('end', ''))}</end>")
                self.indent_level -= 1
                self.output.append(f"{self.add_indent()}</time>")
            elif key == 'schedule' and isinstance(value, dict):
                self.output.append(f"{self.add_indent()}<schedule>")
                self.indent_level += 1
                weeks = value.get('weeks', [])
                if weeks:
                    self.output.append(f"{self.add_indent()}<weeks>")
                    self.indent_level += 1
                    for week in weeks:
                        self.output.append(f"{self.add_indent()}<week>{self.serialize_value(week)}</week>")
                    self.indent_level -= 1
                    self.output.append(f"{self.add_indent()}</weeks>")
                self.indent_level -= 1
                self.output.append(f"{self.add_indent()}</schedule>")
            elif key == 'groups' and isinstance(value, list):
                self.output.append(f"{self.add_indent()}<groups>")
                self.indent_level += 1
                for group in value:
                    self.output.append(f"{self.add_indent()}<group>{self.serialize_value(group)}</group>")
                self.indent_level -= 1
                self.output.append(f"{self.add_indent()}</groups>")
            elif key == 'location' and isinstance(value, dict):
                self.output.append(f"{self.add_indent()}<location>")
                self.indent_level += 1
                self.output.append(
                    f"{self.add_indent()}<address>{self.serialize_value(value.get('address', ''))}</address>")
                if value.get("specific"):
                    self.output.append(
                        f"{self.add_indent()}<specific>{self.serialize_value(value.get('specific', ''))}</specific>")
                self.indent_level -= 1
                self.output.append(f"{self.add_indent()}</location>")
            else:
                self.output.append(f"{self.add_indent()}<{key}>{self.serialize_value(value)}</{key}>")
        self.indent_level -= 1
        self.output.append(f"{self.add_indent()}</lecture>")

    def serialize_group(self, group_data):
        self.output.append(f"{self.add_indent()}<group>")
        self.indent_level += 1
        for key, value in group_data.items():
            self.output.append(f"{self.add_indent()}<{key}>{self.serialize_value(value)}</{key}>")
        self.indent_level -= 1
        self.output.append(f"{self.add_indent()}</group>")

    def serialize(self, binary_data):
        self.output = []
        self.indent_level = 0
        self.output.append('<?xml version="1.0" encoding="UTF-8"?>')
        self.output.append("<schedule>")
        self.indent_level += 1
        self.output.append(f"{self.add_indent()}<lectures>")
        self.indent_level += 1
        for lecture in binary_data.get('lectures', []):
            self.serialize_lecture(lecture)
        self.indent_level -= 1
        self.output.append(f"{self.add_indent()}</lectures>")
        self.output.append(f"{self.add_indent()}<groups>")
        self.indent_level += 1
        for group in binary_data.get('groups', []):
            self.serialize_group(group)
        self.indent_level -= 1
        self.output.append(f"{self.add_indent()}</groups>")
        self.indent_level -= 1
        self.output.append("</schedule>")
        return "\n".join(self.output)


def performance_test():
    with open("schedule.ron", "r", encoding="utf-8") as f:
        ron_content = f.read()

    iterations = 100
    results = {}

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        binary = BinarySerializer.to_binary(data)
        end = time.perf_counter()
        times.append(end - start)
    avg1 = statistics.mean(times) * 1000
    results["RON→бинарный"] = avg1
    print(f"RON→бинарный: {avg1:.2f} мс")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        serializer = TomlSerializerCustom()
        toml_content = serializer.serialize(data)
        end = time.perf_counter()
        times.append(end - start)
    avg2 = statistics.mean(times) * 1000
    results["бинарный→TOML свой"] = avg2
    print(f"бинарный→TOML свой: {avg2:.2f} мс")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        toml_content = toml.dumps(data)
        end = time.perf_counter()
        times.append(end - start)
    avg3 = statistics.mean(times) * 1000
    results["бинарный→TOML библиотека"] = avg3
    print(f"бинарный→TOML библиотека: {avg3:.2f} мс")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        serializer = XmlSerializer()
        xml_content = serializer.serialize(data)
        end = time.perf_counter()
        times.append(end - start)
    avg4 = statistics.mean(times) * 1000
    results["бинарный→XML"] = avg4
    print(f"бинарный→XML: {avg4:.2f} мс")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        binary = BinarySerializer.to_binary(data)
        restored = BinarySerializer.from_binary(binary)
        serializer = TomlSerializerCustom()
        toml_content = serializer.serialize(restored)
        end = time.perf_counter()
        times.append(end - start)
    avg5 = statistics.mean(times) * 1000
    results["RON→бинарный→TOML свой"] = avg5
    print(f"RON→бинарный→TOML свой: {avg5:.2f} мс")

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        parser = RonDeserializer()
        data = parser.deserialize(ron_content)
        binary = BinarySerializer.to_binary(data)
        restored = BinarySerializer.from_binary(binary)
        toml_content = toml.dumps(restored)
        end = time.perf_counter()
        times.append(end - start)
    avg6 = statistics.mean(times) * 1000
    results["RON→бинарный→TOML библиотека"] = avg6
    print(f"RON→бинарный→TOML библиотека: {avg6:.2f} мс")


if __name__ == "__main__":
    performance_test()