import re


VARIABLE_PATTERN = re.compile(r"{([^}]+)}")


def variables(template):
    return VARIABLE_PATTERN.findall(template)


def expand(template, values):
    result = template
    for key, value in values.items():
        result = result.replace("{" + key + "}", str(value))
    return result
