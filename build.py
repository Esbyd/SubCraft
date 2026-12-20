#!/usr/bin/env python3
"""Rebuild sub.html from src/ + images/ + config.json (same engine as the panel)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'panel'))
os.environ.setdefault('APP_DIR', os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('THEME_DIR', os.path.dirname(os.path.abspath(__file__)))
import panel
print('sub.html built:', panel.build(panel.load_cfg()) // 1024, 'KB')
