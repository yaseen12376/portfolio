"""The key poses of every section, as stances on the page (1440 x 900): one look at the whole site before anything moves.

  python acts/poses.py <page views dir> <out dir> [ids] [--dressed]     clay pictures on the page
  python acts/poses.py --write [ids]                        writes P/anim/pose_<id>.npz for cloth.py, wear.py and pose_render.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pose import *

E = X.E
POCKET_L = dict(at=(0.089, -0.045, 0.172), of='pelvis', fingers=(-0.26, -0.14, -0.955), palm=(-0.93, 0.32, 0.18), pose='inpocket', tip='knuckles', elbow=(0.55, 0.8, -0.25))      # his fingers in the jeans up to the knuckles, the thumb out
POCKET_R = dict(at=(-0.102, -0.045, 0.172), of='pelvis', fingers=(0.26, -0.14, -0.955), palm=(0.93, 0.32, 0.18), pose='inpocket', tip='knuckles', elbow=(-0.55, 0.8, -0.25))
THIGH_L = dict(at=(0.080, 0.010, 0.450), fingers=(-0.12, -0.50, -0.86), palm=(-0.12, 0.86, -0.50), pose='lay', elbow=(0.85, 0.40, 0.1))      # bent forward, hips behind him: the hand along the thigh
THIGH_R = dict(at=(-0.080, 0.010, 0.450), fingers=(0.12, -0.50, -0.86), palm=(0.12, 0.86, -0.50), pose='lay', elbow=(-0.85, 0.40, 0.1))
CHIN_R = dict(at=(-0.004, -0.184, 0.590), of='head', fingers=(0.42, -0.30, 0.86), palm=(0.42, 0.88, 0.10), pose='chin', tip=0, elbow=(-0.42, -0.10, -0.90))
BACK_L = dict(at=(0.052, 0.112, 0.235), of='pelvis', fingers=(-0.92, 0.05, -0.38), palm=(0.10, 0.95, 0.10), pose='hold', elbow=(0.85, 0.45, -0.2))
BACK_R = dict(at=(-0.062, 0.112, 0.235), of='pelvis', fingers=(0.92, 0.05, -0.38), palm=(-0.10, 0.95, 0.10), pose='hold', elbow=(-0.85, 0.45, -0.2))
UP = lambda x, y, z, yaw=0, **k: dict(at=(x, y, z), yaw=yaw, air=1, **k)

# id, page view, scale (px for one unit; he is 1.27 tall), where his place on the floor is on the page, and the pose
POSES = [
    # ---- hero
    dict(id='hero_a', on_page='h0', k=1120, at=(815, 1500), yaw=24, pelvis=(-4, 0, 0), chest=(2, -2, -4), head=(16, 6, 7), hips=(0, 0), on='R', L=(0.09, -0.05, 20), R=(-0.05, 0.02, -8), handR=CHIN_R, face='think', eyes=(1.6, -1.6, 1.75), clav=(0, 3)),
    dict(id='hero_b', on_page='h1', k=560, at=(800, 806), yaw=-62, pelvis=(8, -2, 3), chest=(24, 1, -3), head=(54, 2, -4), hips=(0.012, -0.055), on='L', L=(0.055, -0.120, 14), R=dict(at=(-0.050, 0.105, None), yaw=-6, pitch=52), handL=POCKET_L, swing=(0, 16), bend=(0, 22), face='notice', eyes='us'),
    dict(id='hero_c', on_page='h3', k=560, at=(745, 862), yaw=12, pelvis=(4, 1, -5), chest=(-4, 2, 5), head=(-9, 1, -4), hips=(0.040, 0.0), on='L', L=(0.058, 0.0, 16), R=(-0.120, -0.055, -24), handL=POCKET_L, face='warm'),
    # ---- the store
    dict(id='work_a', on_page='work', k=440, at=(1268, 590), yaw=-16, pelvis=(0, -14, 2), chest=(-4, -13, 3), head=(-14, -25, 7), hips=(0.0, 0.07), on='both', knee=0.97, L=(0.07, -0.04, 10), R=(-0.07, 0.06, -16), handL=dict(at=(0.120, -0.265, 0.632), fingers=(0.35, -0.93, -0.08), palm=(0, -0.05, -1), pose='lay', hold=1.0, elbow=(0.50, 0.30, -0.80)), handR=CHIN_R, face=dict(E['small'], browOutR=0.5, browInL=-0.2, knit=0.2), eyes=(-0.65, -0.45, 0.42)),
    dict(id='work_b', on_page='work', k=440, at=(1278, 590), yaw=-14, pelvis=(0, -12, 2), chest=(-10, -20, 3), head=(-10, -27, 2), hips=(0.01, 0.06), on='both', knee=0.98, L=(0.07, -0.04, 10), R=(-0.07, 0.07, -16), handL=dict(at=(0.105, -0.265, 0.632), of='world', fingers=(0.05, -0.99, -0.05), palm=(0, -0.05, -1), pose='lay', hold=1.0, elbow=(0.50, 0.30, -0.80)), handR=dict(at=(-0.084, -0.290, 0.490), of='world', fingers=(-0.10, -0.48, -0.87), palm=(0.15, 0.85, -0.48), pose='point', tip=0, elbow=(-0.75, 0.3, 0.1)), face=dict(E['focus'], knit=0.5, browInL=-0.5, browInR=-0.3, browOutR=0.3, smileL=0.40, press=0.3, frown=0.0, squintL=0.4, squintR=0.3), eyes=(-0.12, -0.50, 0.46), slide=0.008),
    dict(id='work_c', on_page='work', k=440, at=(1268, 590), yaw=-6, pelvis=(2, -6, 3), chest=(4, -8, 5), head=(4, -5, 6), hips=(0.02, 0.06), on='both', knee=0.98, L=(0.07, 0.02, 10), R=(-0.07, 0.02, -10), handL=dict(at=(0.125, -0.255, 0.632), fingers=(0.30, -0.95, -0.05), palm=(0, -0.05, -1), pose='lay', hold=1.0, elbow=(0.50, 0.30, -0.80)), handR=dict(at=(-0.170, -0.185, 0.450), of='chest', fingers=(-0.10, -0.12, 0.98), palm=(0.25, -0.96, -0.05), pose='one', elbow=(-0.55, 0.10, -0.85)), face='over', slide=0.016, clav=(0, 4)),
    # ---- the jars
    dict(id='shelf_a', on_page='row0', k=350, at=(492, 640), yaw=66, pelvis=(5, 0, 2), chest=(-8, -2, -1), head=(-24, 0, 2), hips=(0.0, 0.0), high=0.492, L=UP(0.036, -0.165, 0.034, 6, pitch=-16), R=dict(at=(-0.034, 0.128, None), yaw=-4, pitch=42), swing=(-14, 15), bend=(12, 20), face='small', eyes=(1.6, -1.6, 0.95)),
    dict(id='shelf_b', on_page='row0', k=350, at=(955, 640), yaw=-18, pelvis=(4, 1, 5), chest=(-2, 2, -5), head=(-20, -10, 5), hips=(-0.042, 0.0), on='R', R=(-0.058, 0.0, -12), L=(0.100, -0.055, 24), handL=dict(at=(-0.036, -0.150, 0.402), of='chest', fingers=(-0.95, 0.05, 0.14), palm=(0.08, 0.99, 0.08), pose='hold', elbow=(0.62, -0.25, -0.75)), handR=dict(at=(0.050, -0.118, 0.385), of='chest', fingers=(0.95, 0.16, 0.10), palm=(-0.12, 0.98, -0.10), pose='hold', elbow=(-0.62, -0.25, -0.75)), face=dict(E['small'], browOutL=0.5, browInL=0.1, press=0.35), eyes=(-0.75, -0.60, 0.42)),
    dict(id='shelf_c', on_page='row6', k=350, at=(492, 640), yaw=20, pelvis=(-4, 1, 5), chest=(4, 2, -4), head=(26, -13, -5), hips=(-0.042, 0.0), on='R', R=(-0.058, 0.0, -14), L=(0.100, -0.050, 24), handL=dict(at=(0.1040, -0.1580, 0.7350), of='head', fingers=(-0.10, -0.30, 0.95), palm=(-0.97, 0.20, -0.02), pose='pinch', tip=0, keep=(0.6, 0.6, 0.6), elbow=(0.62, -0.10, -0.78)), handR=POCKET_R, face=dict(E['over'], browInR=0.5, browOutR=0.9, browInL=-0.1, browOutL=0.1, press=0.35, smileL=0.45, smileR=0.15), eyes=(0.85, -0.55, 0.62)),
    dict(id='shelf_d', on_page='row9', k=350, at=(372, 640), yaw=-46, pelvis=(0, -5, 2), chest=(-2, -8, 3), head=(-18, -24, -5), hips=(0.0, -0.004), on='L', knee=0.992, L=(0.056, 0.030, 20), R=(-0.052, -0.095, -8), handR=CHIN_R, handL=POCKET_L, face=dict(E['doubt'], frown=0.25, side=0.5, smileL=0.15), eyes=(-0.46, -0.20, 0.42)),
    dict(id='shelf_e', on_page='row3', k=350, at=(948, 640), yaw=42, pelvis=(0, 1, -4), chest=(-2, 2, 3), head=(14, -4, 0), hips=(0.034, 0.0), on='L', L=(0.056, 0.0, 14), R=(-0.095, -0.040, -20), handL=POCKET_L, swing=(0, 2), bend=(0, 13), face=dict(browOutL=0.45, browOutR=0.45, browInL=0.35, browInR=0.35, press=0.65, lid=0.25, smileL=0.20, smileR=0.10), eyes=(0.66, -0.26, 0.74)),
    # ---- a case study
    dict(id='case_a', on_page='case', k=445, at=(905, 668), yaw=38, pelvis=(0, -5, -2), chest=(0, -7, -3), head=(22, -27, 4), hips=(0.0, -0.004), on='R', knee=0.992, L=(0.052, -0.095, 8), R=(-0.056, 0.030, -20), handR=POCKET_R, handL=dict(at=(0.004, -0.196, 0.754), of='head', fingers=(-0.42, 0.25, 0.87), palm=(-0.30, 0.90, -0.35), pose='push', tip=0, keep=(0.6, 0.6, 0.6), elbow=(0.55, -0.35, -0.75)), face=dict(E['small'], browInL=0.3, browInR=0.3, browOutL=0.4, browOutR=0.4), eyes=(0.58, -0.08, 0.32)),
    dict(id='case_b', on_page='case', k=445, at=(915, 668), yaw=10, pelvis=(-4, 1, 5), chest=(6, 2, -5), head=(-10, 1, 5), hips=(-0.045, 0.0), on='R', R=(-0.058, 0.0, -14), L=(0.105, -0.055, 26), handR=POCKET_R, handL=dict(at=(0.285, -0.135, 0.640), fingers=(0.78, -0.60, 0.10), palm=(-0.20, -0.30, 0.93), pose='open', elbow=(0.35, 0.50, -0.82)), face='grin', clav=(3, 0)),
    dict(id='case_c', on_page='case', k=445, at=(996, 668), yaw=34, pelvis=(2, -3, -3), chest=(4, -5, -6), head=(28, -24, 2), hips=(0.020, 0.010), on='both', knee=0.965, L=(0.080, -0.090, 18), R=(-0.075, 0.045, -22), handL=dict(at=(0.326, -0.020, 0.717), of='world', fingers=(0.93, -0.10, -0.20), palm=(-0.15, -0.55, -0.80), pose='knob', tip=(0.0, 0.082, 0.036), keep=(0.8, 0.8, 0.8), elbow=(0.45, 0.60, -0.45), elbow_of='floor'), handR=dict(at=(0.192, -0.165, 0.575), of='world', fingers=(0.90, -0.25, 0.20), palm=(0.50, 0.55, -0.60), pose='steady', tip=1, keep='free', elbow=(-0.60, 0.10, -0.80)), face=dict(E['focus'], browInL=-0.35, browInR=-0.2, knit=0.5, press=0.75, frown=0.2, lid=-0.2), eyes=(0.42, -0.10, 0.50)),
    dict(id='case_d', on_page='next', k=292, at=(1350, 664), yaw=-12, pelvis=(4, -2, -5), chest=(-6, -4, 6), head=(-6, -4, 7), hips=(0.045, 0.0), on='L', L=(0.058, 0.0, 14), R=(-0.105, -0.055, -28), handL=POCKET_L, handR=dict(at=(-0.226, -0.135, 0.545), fingers=(-0.80, -0.58, -0.08), palm=(0.22, -0.62, 0.74), pose='open', elbow=(-0.45, 0.50, -0.75)), face='warm'),
    # ---- 404
    dict(id='lost_a', on_page='lost', k=445, at=(934, 668), yaw=42, pelvis=(0, -6, -2), chest=(2, -10, -3), head=(28, -28, 5), hips=(0.0, -0.004), on='R', knee=0.992, L=(0.052, -0.095, 8), R=(-0.056, 0.030, -20), handL=dict(at=(0.350, -0.085, 0.485), of='world', fingers=(0.84, -0.30, -0.30), palm=(-0.10, 0.35, -0.90), pose='touch', tip=0, keep='free', elbow=(0.45, 0.35, -0.8)), handR=POCKET_R, face=dict(E['doubt'], browInL=0.5, browOutL=0.8, browInR=0.6, browOutR=0.8, squintL=0, side=0.2, frown=0.2, press=0.3), eyes=(0.68, -0.05, 0.30)),
    dict(id='lost_b', on_page='lost', k=445, at=(1338, 668), yaw=-40, pelvis=(0, -3, 2), chest=(-2, -8, 3), head=(-20, -27, -4), hips=(0.0, -0.004), on='L', knee=0.992, L=(0.056, 0.030, 20), R=(-0.052, -0.095, -8), handR=CHIN_R, handL=POCKET_L, face=dict(E['doubt'], browInL=0.4, browOutL=0.6, browInR=0.5, browOutR=0.7, squintL=0, side=0.2, frown=0.2, press=0.3), eyes=(-0.46, -0.10, 0.38)),
    dict(id='lost_c', on_page='lost', k=445, at=(915, 668), yaw=4, pelvis=(-3, 1, 4), chest=(4, 1, -5), head=(-5, -2, 9), hips=(-0.040, 0.0), on='R', R=(-0.058, 0.0, -14), L=(0.105, -0.050, 24), handL=POCKET_L, handR=dict(at=(-0.262, -0.165, 0.660), fingers=(-0.62, -0.74, 0.14), palm=(0.20, -0.25, 0.94), pose='open', elbow=(-0.35, 0.45, -0.82)), face=dict(E['over'], browInL=0.9, browInR=0.95, browOutL=0.5, browOutR=0.6, press=0.55, smileL=0.45, smileR=0.10, side=0.45), clav=(5, 7), slide=0.008),
    # ---- about: the word "system,"
    dict(id='about_a', on_page='about', k=300, at=(564, 514), yaw=-48, pelvis=(0, -13, 0), chest=(-2, -13, 3), head=(-18, -21, -4), hips=(0.0, 0.050), on='both', knee=0.90, L=(0.072, 0.070, 22), R=(-0.066, -0.120, -10), handR=dict(at=(-0.186, -0.010, 0.440), of='world', fingers=(-0.90, -0.28, -0.12), palm=(-0.14, 0.02, 0.98), pose='lay', elbow=(-0.55, 0.45, -0.70)), handL=dict(at=(-0.181, -0.190, 0.590), of='world', fingers=(-0.92, 0.25, -0.12), palm=(-0.12, 0.05, -0.99), pose='lay', elbow=(0.7, 0.2, -0.5)), face=dict(E['focus'], press=0.8, lid=0.1, browInL=-0.5, browInR=-0.5), eyes=(-0.50, -0.12, 0.46)),
    dict(id='about_b', on_page='about', k=300, at=(632, 514), yaw=-42, pelvis=(2, 2, 6), chest=(6, 4, -5), head=(-4, -4, -14), hips=(0.044, 0.010), on='L', L=(0.058, 0.020, 16), R=(-0.085, -0.075, -16), handL=POCKET_L, swing=(0, 0), bend=(0, 14), face=dict(E['small'], blinkR=1.0, blinkL=0.0, squintL=0.45, browInR=-0.4, browOutL=0.6, smileL=0.6, smileR=0.2), eyes=(-0.95, -0.50, 0.70)),
    dict(id='about_c', on_page='about', k=300, at=(594, 514), yaw=-50, pelvis=(0, -3, 2), chest=(0, -5, 3), head=(-12, -23, 2), hips=(0.0, -0.004), on='L', knee=0.992, L=(0.056, 0.030, 20), R=(-0.052, -0.095, -8), handR=dict(at=(-0.300, -0.060, 0.505), of='world', fingers=(-0.90, -0.25, -0.05), palm=(0.05, 0.80, -0.55), pose='one', tip=0, keep='free', elbow=(-0.35, 0.45, -0.85)), handL=POCKET_L, face=dict(E['small'], press=0.3, squintL=0.4, squintR=0.4, browOutL=0.4), eyes=(-0.46, -0.12, 0.52)),
    # ---- toolkit
    dict(id='tool_a', on_page='toolkit', k=430, at=(1240, 648), yaw=-34, pelvis=(2, -3, 4), chest=(-4, -10, 2), head=(-10, -24, -2), hips=(0.030, 0.006), on='L', L=(0.058, 0.040, 18), R=(-0.065, -0.080, -12), handL=dict(at=(0.275, -0.150, 0.488), of='world', fingers=(0.05, -0.62, -0.78), palm=(-0.15, 0.70, -0.70), pose='drape', tip='knuckles', keep=(1.0, 1.5, 0.4), hold=1.5, elbow=(0.05, 0.95, -0.30)), handR=dict(at=(-0.205, -0.170, 0.600), of='world', fingers=(-0.40, -0.42, -0.81), palm=(0.30, -0.90, 0.32), pose='grip', elbow=(-0.62, 0.45, -0.65)), face=dict(E['focus'], browInL=-0.4, browInR=-0.3, press=0.5, smileL=0.35, lid=-0.2), eyes=(-0.62, -0.42, 0.44)),
    dict(id='tool_b', on_page='toolkit', k=430, at=(1235, 648), yaw=-14, pelvis=(-4, 2, 4), chest=(-10, 4, -6), head=(6, 1, 5), hips=(-0.03, 0.02), on='R', R=(-0.055, 0.0, -12), L=(0.095, -0.03, 22), handR=dict(at=(-0.225, -0.190, 0.610), fingers=(-0.63, -0.73, -0.27), palm=(0.69, -0.68, 0.22), pose='grip', elbow=(-0.55, 0.25, -0.8)), handL=dict(at=(0.255, -0.130, 0.488), of='world', fingers=(0.05, -0.62, -0.78), palm=(-0.10, 0.70, -0.70), pose='drape', tip='knuckles', keep=(1.0, 1.5, 0.4), hold=1.5, elbow=(0.05, 0.95, -0.30)), face='warm'),
    # ---- experience: seated on the line
    dict(id='exp_a', on_page='experience', k=440, at=(1304, 564), yaw=-54, pelvis=(0, 7, 1), chest=(4, 1, -3), head=(6, -13, 2), hips=(0.0, 0.0), high=0.500, L=UP(0.064, -0.240, 0.150, 12, pitch=16, knee=(0.12, -1, 0.9)), R=UP(-0.066, -0.272, 0.176, -8, pitch=10, knee=(-0.12, -1, 0.9)), handL=dict(at=(0.205, -0.095, 0.466), of='world', fingers=(0.30, -0.56, -0.78), palm=(0.10, 0.70, -0.70), pose='drape', tip='knuckles', keep=(1.0, 1.5, 0.4), hold=1.5, elbow=(0.05, 0.95, -0.25)), handR=dict(at=(-0.085, -0.235, 0.345), of='chest', fingers=(0.55, -0.55, 0.10), palm=(0.65, 0.65, 0.0), pose='grip', elbow=(-0.70, 0.1, -0.70)), face='small', eyes=(-1.4, -1.0, 0.42)),
    dict(id='exp_b', on_page='experience', k=440, at=(1304, 564), yaw=-48, pelvis=(0, 7, 2), chest=(14, 3, -4), head=(38, 1, 4), hips=(0.0, 0.0), high=0.500, L=UP(0.064, -0.240, 0.150, 12, pitch=16, knee=(0.12, -1, 0.9)), R=UP(-0.066, -0.272, 0.176, -8, pitch=10, knee=(-0.12, -1, 0.9)), handL=dict(at=(0.205, -0.095, 0.466), of='world', fingers=(0.30, -0.56, -0.78), palm=(0.10, 0.70, -0.70), pose='drape', tip='knuckles', keep=(1.0, 1.5, 0.4), hold=1.5, elbow=(0.05, 0.95, -0.25)), handR=dict(at=(-0.180, -0.215, 0.470), of='chest', fingers=(0.60, -0.55, 0.15), palm=(0.60, 0.70, 0.0), pose='grip', elbow=(-0.70, 0.1, -0.75)), face='warm'),
    # ---- contact
    dict(id='contact_a', on_page='contact', k=475, at=(893, 864), yaw=8, pelvis=(2, 0, 7), chest=(-4, 1, 9), head=(-8, -2, -7), hips=(0.030, 0.0), on='R', knee=0.992, R=(-0.030, 0.0, -6), L=dict(at=(-0.090, -0.115, None), yaw=-14, pitch=34, knee=(-0.2, -1, 0)), handL=dict(at=(-0.036, -0.150, 0.402), of='chest', fingers=(-0.95, 0.05, 0.14), palm=(0.08, 0.99, 0.08), pose='hold', elbow=(0.62, -0.25, -0.75)), handR=dict(at=(0.050, -0.118, 0.385), of='chest', fingers=(0.95, 0.16, 0.10), palm=(-0.12, 0.98, -0.10), pose='hold', elbow=(-0.62, -0.25, -0.75)), face='warm'),
    dict(id='contact_b', on_page='contact', k=475, at=(805, 864), yaw=-56, pelvis=(0, -6, 0), chest=(-8, -26, 0), head=(-8, -36, -2), hips=(0.0, 0.010), high=0.258, L=(0.062, -0.145, 8), R=UP(-0.050, 0.262, 0.034, -4, pitch=118, knee=(-0.15, -0.55, -0.85)), handR=dict(at=(-0.205, -0.125, 0.205), of='world', fingers=(-0.55, -0.35, -0.76), palm=(0.62, 0.42, -0.66), pose='pinch', tip=0, elbow=(-0.5, 0.6, -0.3)), handL=dict(at=(0.062, -0.150, 0.345), fingers=(-0.25, -0.92, -0.30), palm=(0, 0.05, -1), pose='lay', elbow=(0.85, 0.3, 0.1)), face=dict(E['small'], press=0.4), eyes=(-0.33, -0.18, 0.10)),
    dict(id='contact_c', on_page='contact', k=475, at=(775, 864), yaw=-20, pelvis=(-4, 1, 5), chest=(4, 1, -6), head=(0, -20, 6), hips=(-0.045, 0.0), on='R', R=(-0.058, 0.0, -14), L=(0.105, -0.050, 24), handR=dict(at=(-0.090, -0.215, 0.335), of='chest', fingers=(0.35, -0.70, 0.45), palm=(0.70, 0.55, 0.30), pose='pinch', elbow=(-0.70, 0.0, -0.75)), handL=POCKET_L, face=dict(E['small'], browOutL=0.6, browOutR=0.5, smileL=0.8, smileR=0.4, press=0.35), eyes=(-0.08, -0.34, 0.70)),
    dict(id='contact_d', on_page='contact', k=475, at=(775, 864), yaw=6, pelvis=(10, -4, 2), chest=(20, -7, 2), head=(-6, 0, 4), hips=(0.030, -0.060), on='L', knee=0.965, L=(0.070, -0.130, 12), R=dict(at=(-0.085, 0.100, None), yaw=-20, pitch=44), handR=dict(at=(-0.285, -0.290, 0.700), fingers=(-0.92, -0.36, 0.12), palm=(0.20, -0.20, -0.95), pose='deal', keep=(1.6, 1.6, 1.2), elbow=(-0.50, 0.35, -0.80)), handL=None, swing=(-14, 0), bend=(20, 0), face='grin'),
]
LENS, W_, H_, EL = 85.0, 1440, 900, 3.0
STORE = [(1080, 290), (1200, 329), (1230, 295), (1330, 322), (1314, 455), (1250, 575), (1080, 700)]      # what of the store stands before him


def camera(s, floor):
    """The page as the picture: his place on the floor falls on s['at'], one unit there is s['k'] px."""
    e = np.radians(s.get('el', EL)); up = np.array([0, np.sin(e), np.cos(e)]); at = np.array([0, 0, floor]) - np.array([1.0, 0, 0]) * (s['at'][0] - W_ / 2) / s['k'] + up * (s['at'][1] - H_ / 2) / s['k']; return at + np.array([0, -np.cos(e), np.sin(e)]) * LENS / 24 * H_ / s['k'], at


def main():
    from stage import D, Look
    a = sys.argv[1:]; write, worn = '--write' in a, '--dressed' in a; a = [x for x in a if x[:2] != '--']; ids = (a[0] if write and a else a[2] if len(a) > 2 else '').split(','); use = [s for s in POSES if not ids[0] or s['id'] in ids or s['id'].split('_')[0] in ids]; rig = Rig(); look = Look(rig); out = []
    for s in use:
        d = stand(rig, look, s); loc, at = camera(s, rig.floor); d.update(fps=30, still=1, floor=rig.floor, cam=loc[None], cam_at=at[None], cam_lens=LENS, size=np.array((W_, H_))); out.append(d)
        if write:
            np.savez(os.path.join(D, 'P', 'anim', f"pose_{s['id']}.npz"), **d)
    if write:
        return
    import preview as V
    import quick as Q
    from PIL import Image
    n = len(use); f = np.arange(n); d = {k: np.concatenate([o[k] for o in out]) for k in ('R', 'root', 'fingersL', 'fingersR', 'face', 'gaze', 'slide')}
    if worn:      # with the clothes dress_poses.py settled
        c = [np.load(os.path.join(D, 'P', 'anim', f"pose_{s['id']}_cloth.npz")) for s in use]; d['cloth'] = {k: np.concatenate([x[k] for x in c]) for k in c[0].files}
    pts, p = V.points(rig, look, X.Face(), d, f)
    if not worn:
        import pocketing as K
        pts['trousers'] = K.cover(pts['trousers'], look, {s: pts['hand' + s] for s in 'LR'}, {s: np.concatenate([o['pocket' + s] for o in out]) for s in 'LR'})
    os.makedirs(a[1], exist_ok=True); sheet = []
    for i, s in enumerate(use):
        him = Q.picture(look, pts, i, dict(loc=out[i]['cam'][0], at=out[i]['cam_at'][0], lens=LENS, cut=1), W_, H_, 1); pg = Image.open(os.path.join(a[0], {'row0': 'row0_bare', 'row6': 'row6_bare', 'row9': 'row9_bare', 'row3': 'row3_bare'}.get(s['on_page'], s['on_page'] + ('_words' if s['on_page'][0] == 'h' and s['on_page'][1:].isdigit() else '_bare')) + '.png')).convert('RGBA'); bg = Image.new('RGBA', pg.size, (52, 44, 96, 255)); pic = Image.alpha_composite(Image.alpha_composite(bg, him), pg) if s['on_page'][0] == 'h' and s['on_page'][1:].isdigit() else Image.alpha_composite(pg, him); pic.convert('RGB').save(os.path.join(a[1], s['id'] + '.png')); x, y = s['at']; h = 1.45 * s['k']; box = (x - h / 2, y - 1.36 * s['k'], x + h / 2, y + 0.09 * s['k']); sheet.append(pic.convert('RGB').crop(tuple(int(v) for v in box)).resize((420, 420), Image.LANCZOS))
    o = Image.new('RGB', (420 * min(6, n), 420 * -(-n // 6)))
    for i, x in enumerate(sheet):
        o.paste(x, (420 * (i % 6), 420 * (i // 6)))
    o.save(os.path.join(a[1], 'all.png'))


if __name__ == '__main__':
    main()
