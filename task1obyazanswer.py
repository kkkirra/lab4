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


def task1obyazanswer():
    with open("schedule.ron", "r", encoding="utf-8") as file:
        ron_content = file.read()

    deserializer = RonDeserializer()
    binary_data = deserializer.deserialize(ron_content)

    return binary_data


if __name__ == "__main__":
    binary_object = task1obyazanswer()
    print(binary_object)