#!/usr/bin/env python3
"""Rebuild sub.html from src/ + images/ + active template config.json (same engine as the panel)."""
import os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'panel'))
os.environ.setdefault('APP_DIR', ROOT)
os.environ.setdefault('THEME_DIR', ROOT)

import panel

cfg = panel.load_cfg()
size = panel.build(cfg)
print(f'sub.html built ({panel.active_tpl()}): {size // 1024} KB')
