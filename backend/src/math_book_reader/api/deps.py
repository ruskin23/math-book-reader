from fastapi import Request

from math_book_reader.container import Container


def get_container(request: Request) -> Container:
    return request.app.state.container
