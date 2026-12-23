"""Portable inference for the selected NY HERDS research models."""
from .ny_beds import features


def tree_value(tree, x):
    while isinstance(tree, list):
        index, threshold, strict, left, right = tree
        tree = left if (x[index] < threshold if strict else x[index] <= threshold) else right
    return tree


def estimate(spec, x):
    if spec["name"] == "ridge":
        value = sum(a*b for a,b in zip(spec["weights"], x))
    else:
        value = sum(tree_value(t, x) for t in spec["trees"]) * spec["scale"]
    return max(0.0, value)


def forecast(models, history, origin):
    output = []
    for lead in range(1, 8):
        spec = models[str(lead)]
        x = features(history, origin, lead)
        output.append(None if x is None else estimate(spec, x))
    return output
