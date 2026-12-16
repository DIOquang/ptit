# -*- coding: utf-8 -*-
import dg_uml
import dg_arch
from thesis_lib import Fig


def F(name, width=None):
    mod = dg_uml if name in dg_uml.DIMS else dg_arch
    fn = getattr(mod, name)
    w, h = mod.DIMS[name]
    return Fig(fn, w, h, width)
