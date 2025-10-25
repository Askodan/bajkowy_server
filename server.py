import asyncio
import tornado
import logging
import json
import os
from urllib.parse import unquote

data_location = "server_data"
port = 8402

class FilePathGenerator:
    def __init__(self, name):
        self.name = name
        self.directory = self.__extract_directory()
        self.path = self.__make_path()

    def save(self, name, image):
        path = os.path.join(self.path, name+".jpg")
        print(f"zapisuje do {path}")
        cv2.imwrite(path, image)

    def save_input_file(self, data):
        self.__save_file(self.get_input_path(), data)

    def get_input_path(self):
        return os.path.join(self.path, self.name)

    def save_meta_file(self, data):
        with open(self.get_meta_path(), 'w') as f:
            json.dump(data, f)

    def get_meta_path(self):
        return os.path.join(self.path, "metadata.json")

    def __save_file(self, filepath, data):
        if not os.path.exists(data_location):
            os.mkdir(data_location)
        if not os.path.exists(self.path):
            os.mkdir(self.path)
        with open(filepath, "wb") as f:
            f.write(data)

    def __extract_directory(self):
        directory, _ = os.path.splitext(self.name)
        return directory

    def __make_path(self):
        return os.path.join(data_location, self.directory)
        
        
@tornado.web.stream_request_body
class BajkaHandler(tornado.web.RequestHandler):
    def get(self):
        remote_ip = self.request.remote_ip
       # self.request.headers.get("X-Forwarded-For")
       # self.request.headers.get("X-Real-IP")
        print(f"{remote_ip} asks for list")
        saved_files = os.listdir(data_location)
        result = {}
        for svdf in saved_files:
            path = os.path.join(data_location, svdf)
            data = os.listdir(path)
            result[svdf] = data
        self.write(result)
        
    def initialize(self):
        self.bytes_read = 0

    def data_received(self, chunk):
        self.bytes_read += len(chunk)

    def put(self):
        klucz = self.get_argument("klucz")
        print(f"Key is {klucz}")
        for field_name, files in self.request.files.items():
            for info in files:
                filename, content_type = info["filename"], info["content_type"]
                body = info["body"]
                print(f'file {filename} has {len(body)} bytes with content type {content_type}')
                path_generator = FilePathGenerator(klucz)
                path_generator.save_input_file(body)
        self.write("OK")
        
async def make_app():
    path_to_serve = os.path.join(os.getcwd(), data_location)
    if not os.path.exists(path_to_serve):
        os.mkdir(path_to_serve)
    print(f'Starting server at "{path_to_serve}" at port {port}')
    app = tornado.web.Application([
        (r"/bajka", BajkaHandler),
        (r"/bajka/read/(.*)", tornado.web.StaticFileHandler, {'path': path_to_serve}),
    ])
    app.listen(port)
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(make_app())

