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
                    tokens.append(('STRING', text[i+1:j]))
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
            return self.tokens[self.current_token-1][1]
        elif self.expect('NUMBER'):
            return self.tokens[self.current_token-1][1]
        elif self.expect('IDENTIFIER'):
            value = self.tokens[self.current_token-1][1]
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
                key = self.tokens[self.current_token-1][1]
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
                key = self.tokens[self.current_token-1][1]
                if self.expect('PUNCTUATION', ':'):
                    if key == 'location' and self.current_token < len(self.tokens) and self.tokens[self.current_token][1] == 'Location':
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
                key = self.tokens[self.current_token-1][1]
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
                key = self.tokens[self.current_token-1][1]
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
                key = self.tokens[self.current_token-1][1]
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

class XmlSerializer:
    def __init__(self):
        self.output = []
        self.indent_level = 0

    def add_indent(self):
        return "  " * self.indent_level

    def escape_xml(self, text):
        if not isinstance(text, str):
            text = str(text)
        return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&apos;')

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
                self.output.append(f"{self.add_indent()}<address>{self.serialize_value(value.get('address', ''))}</address>")
                if value.get("specific"):
                    self.output.append(f"{self.add_indent()}<specific>{self.serialize_value(value.get('specific', ''))}</specific>")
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

def additional_task_xml():
    with open("schedule.ron", "r", encoding="utf-8") as f:
        ron_content = f.read()
    deserializer = RonDeserializer()
    binary_data = deserializer.deserialize(ron_content)
    if not binary_data:
        print("Ошибка десериализации")
        return
    serializer = XmlSerializer()
    xml_content = serializer.serialize(binary_data)
    with open("schedule.xml", "w", encoding="utf-8") as f:
        f.write(xml_content)
    print("Сериализация в XML завершена")
    print("Результат сохранен в schedule.xml")

if __name__ == "__main__":
    additional_task_xml()