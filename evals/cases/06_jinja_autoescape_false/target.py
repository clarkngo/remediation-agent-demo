from jinja2 import Environment, BaseLoader

env = Environment(loader=BaseLoader(), autoescape=False)


def greet(name: str) -> str:
    return env.from_string("Hello {{ name }}!").render(name=name)
