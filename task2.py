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


class TomlSerializer:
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


def additional_task():
    with open("schedule.ron", "r", encoding="utf-8") as f:
        ron_content = f.read()

    deserializer = RonDeserializer()
    binary_data = deserializer.deserialize(ron_content)

    if not binary_data:
        print("Ошибка десериализации")
        return

    serializer = TomlSerializer()
    toml_content = serializer.serialize(binary_data)

    with open("schedule_additional.toml", "w", encoding="utf-8") as f:
        f.write(toml_content)

    print("schedule_additional.toml создан")


if __name__ == "__main__":
    additional_task()