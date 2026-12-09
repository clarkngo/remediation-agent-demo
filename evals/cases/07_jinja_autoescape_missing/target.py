import jinja2

env = jinja2.Environment(loader=jinja2.DictLoader({"row": "<td>{{ v }}</td>"}))


def cell(v) -> str:
    return env.get_template("row").render(v=v)
