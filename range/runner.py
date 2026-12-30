"""Run one solution against one exercise's referee."""

from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile
import traceback
from dataclasses import dataclass, field


class SolutionError(Exception):
    """The solution cannot be run at all: wrong name, wrong shape, missing file."""


@dataclass
class Outcome:
    check_id: str
    what: str
    ok: bool
    detail: str


@dataclass
class Context:
    exercise: object
    data: str
    work: str
    result: object
    truth: object
    extra: dict = field(default_factory=dict)

    def path(self, *parts):
        return os.path.join(self.work, *parts)

    def data_path(self, *parts):
        return os.path.join(self.data, *parts)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load %s" % path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(exercise, solution_path, keep=False):
    """Import the solution, let it write its artefacts, then score them.

    Returns (outcomes, work_dir). work_dir is None unless keep is set.
    """
    work = tempfile.mkdtemp(prefix="fde-%s-" % exercise.id)
    # A solution may import helpers the exercise ships (classifier.py, checker.py).
    sys.path.insert(0, exercise.root)
    sys.path.insert(0, work)
    try:
        result = None
        if exercise.interface == "module":
            if os.path.isdir(solution_path):
                raise SolutionError("%s is a directory, and this exercise takes a file" % solution_path)
            target = os.path.join(work, "solution.py")
            shutil.copyfile(solution_path, target)
            module = load_module(target, "fde_solution_%s" % exercise.id.replace("-", "_"))
            if not hasattr(module, "solve"):
                found = sorted(
                    name for name in dir(module) if not name.startswith("_") and callable(getattr(module, name))
                )
                raise SolutionError(
                    "%s defines %s, and this exercise calls solve(data_dir, work_dir)"
                    % (os.path.basename(solution_path), ", ".join(found) or "no functions")
                )
            result = module.solve(exercise.data, work)
        elif exercise.interface == "dir":
            if not os.path.isdir(solution_path):
                raise SolutionError("%s is not a directory, and this exercise takes one" % solution_path)
            target = os.path.join(work, "solution")
            shutil.copytree(solution_path, target)
            result = {"solution_dir": target}
        else:
            raise ValueError("unknown interface %r" % exercise.interface)

        referee = load_module(exercise.referee, "fde_referee_%s" % exercise.id.replace("-", "_"))
        truth = referee.truth(exercise.data)
        ctx = Context(exercise=exercise, data=exercise.data, work=work, result=result, truth=truth)
        outcomes = []
        for check in referee.checks():
            try:
                ok, detail = check.run(ctx)
            except Exception:
                lines = traceback.format_exc().strip().splitlines()
                ok, detail = False, "check raised: %s" % lines[-1]
            outcomes.append(Outcome(check.id, check.what, bool(ok), detail))
        return outcomes, (work if keep else None)
    finally:
        for path in (work, exercise.root):
            try:
                sys.path.remove(path)
            except ValueError:
                pass
        if not keep:
            shutil.rmtree(work, ignore_errors=True)
