def argument(line: str, keyword: str) -> str:
    return line[len(keyword) + 1:].strip()


class Metadata:
    def __init__(self, filename: str):
        self.description = ""
        self.title = ""
        self.date = ""
        self.tags = []

        self.read_file(filename)

    def read_file(self, filename: str):
        with open(filename, 'r', encoding="utf-8") as file:
            line = file.readline()
            while line:
                parts = line.split(":")
                keyword = parts[0].lower()
                if keyword == 'title':
                    self.title = argument(line, keyword)
                elif keyword == 'date':
                    self.date = argument(line, keyword)
                elif keyword == 'tags':
                    self.tags = [tag.strip() for tag in argument(line, keyword).split(',')]
                elif keyword == 'include':
                    self.read_file(argument(line, keyword))
                else:
                    self.description += line

                line = file.readline()
