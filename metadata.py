class Metadata:
    def __init__(self, filename: str):
        self.description = ""
        self.title = ""
        self.date = ""
        self.tags = []

        with open(filename, 'r', encoding="utf-8") as file:
            line = file.readline()
            while line:
                parts = line.split(":")
                keyword = parts[0].lower()
                if keyword == 'title':
                    self.title = line[len(keyword) + 1:].strip()
                elif keyword == 'date':
                    self.date = line[len(keyword) + 1:].strip()
                elif keyword == 'tags':
                    self.tags = [tag.strip() for tag in line[len(keyword) + 1:].strip().split(',')]
                else:
                    self.description += line

                line = file.readline()
