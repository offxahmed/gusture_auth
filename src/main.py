# src/main.py
import pygame
import sys
import json
import os
from src.gesture import signature_to_vector, signature_distance
from src.rhythm import quantize_intervals, match_rhythm
from src.storage import load_templates, save_templates
from src.utils import now

pygame.init()
WIDTH, HEIGHT = 900, 600
WIN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gesture Auth (Signature + Rhythm)")

FONT = pygame.font.SysFont("Arial", 18)

BG = (30,30,30)
WHITE = (240,240,240)
RED = (220,80,80)
GREEN = (80,200,120)
BLUE = (80,150,240)

# UI layout
DRAW_RECT = pygame.Rect(20, 60, 560, 520)
INFO_X = 600

# State
drawing = False
current_stroke = []
strokes = []  # we only take single stroke for simplicity
mode = "idle"  # options: 'idle','enroll_sig','verify_sig','enroll_rhythm','verify_rhythm'
user_label = "user1"

templates = load_templates()
if "signatures" not in templates:
    templates = {"signatures": {}, "rhythms": {}}

def draw_ui():
    WIN.fill(BG)
    # title and buttons
    title = FONT.render("Gesture Auth System — Signature & Rhythm", True, WHITE)
    WIN.blit(title, (20,10))
    # buttons labels
    labels = [
        ("Enroll Signature (E)", 20, 40),
        ("Verify Signature (V)", 220, 40),
        ("Enroll Rhythm (R)", 420, 40),
        ("Verify Rhythm (T)", 620, 40),
        ("Clear (C) or Quit (Q)", 20, 560)
    ]
    for txt,x,y in labels:
        WIN.blit(FONT.render(txt, True, WHITE), (x,y))

    # drawing area
    pygame.draw.rect(WIN, (50,50,50), DRAW_RECT)
    pygame.draw.rect(WIN, (100,100,100), DRAW_RECT, 2)

    # strokes
    for s in strokes:
        if len(s) > 1:
            pygame.draw.lines(WIN, BLUE, False, s, 3)
    # current stroke
    if len(current_stroke) > 1:
        pygame.draw.lines(WIN, GREEN, False, current_stroke, 3)

    # info panel
    y = 80
    WIN.blit(FONT.render(f"Mode: {mode}", True, WHITE), (INFO_X, y)); y+=30
    WIN.blit(FONT.render(f"Stored signature for '{user_label}': " + ("Yes" if user_label in templates.get("signatures",{}) else "No"), True, WHITE), (INFO_X, y)); y+=30
    WIN.blit(FONT.render(f"Stored rhythm for '{user_label}': " + ("Yes" if user_label in templates.get("rhythms",{}) else "No"), True, WHITE), (INFO_X, y)); y+=30
    WIN.blit(FONT.render("Instructions:", True, WHITE), (INFO_X, y)); y+=24
    WIN.blit(FONT.render("Draw inside the left box then press Enter to finish stroke.", True, WHITE), (INFO_X, y)); y+=22
    WIN.blit(FONT.render("Rhythm: press SPACE multiple times. Finish by pressing Enter.", True, WHITE), (INFO_X, y)); y+=22
    WIN.blit(FONT.render("Press 'C' to clear drawing. Press 'Q' to quit.", True, WHITE), (INFO_X, y)); y+=22
    pygame.display.flip()

# helper to save signature
def save_signature(user, points):
    templates = load_templates()
    templates.setdefault("signatures", {})
    templates["signatures"][user] = {"points": points}
    save_templates(templates)

def save_rhythm(user, bits, timestamps):
    templates = load_templates()
    templates.setdefault("rhythms", {})
    templates["rhythms"][user] = {"bits": bits, "timestamps": timestamps}
    save_templates(templates)

def verify_signature(user, probe_points, threshold=0.35):
    templates = load_templates()
    sigs = templates.get("signatures",{})
    if user not in sigs:
        return False, None
    template_points = sigs[user]["points"]
    dist = signature_distance(template_points, probe_points)  # lower is better
    return dist <= threshold, dist

def verify_rhythm(user, probe_timestamps, max_hamming=2):
    templates = load_templates()
    rh = templates.get("rhythms", {})
    if user not in rh:
        return False, None
    template_bits = rh[user]["bits"]
    probe_bits = quantize_intervals(probe_timestamps)
    ok, h = match_rhythm(template_bits, probe_bits, max_hamming=max_hamming)
    return ok, h

def run():
    global drawing, current_stroke, strokes, mode
    clock = pygame.time.Clock()
    running = True
    # rhythm capture
    rhythm_times = []
    status_msg = ""
    while running:
        draw_ui()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_q:
                    running = False
                elif ev.key == pygame.K_c:
                    strokes = []
                    current_stroke = []
                    rhythm_times = []
                    status_msg = "Cleared"
                elif ev.key == pygame.K_e:
                    mode = "enroll_sig"
                    status_msg = "Draw signature then press Enter"
                elif ev.key == pygame.K_v:
                    mode = "verify_sig"
                    status_msg = "Draw signature then press Enter to verify"
                elif ev.key == pygame.K_r:
                    mode = "enroll_rhythm"
                    rhythm_times = []
                    status_msg = "Press SPACE to tap rhythm; press Enter to finish"
                elif ev.key == pygame.K_t:
                    mode = "verify_rhythm"
                    rhythm_times = []
                    status_msg = "Press SPACE to tap rhythm; press Enter to finish verify"
                elif ev.key == pygame.K_RETURN:
                    # finish current stroke or finish rhythm
                    if mode in ("enroll_sig","verify_sig"):
                        if current_stroke:
                            strokes.append(current_stroke.copy())
                            current_stroke = []
                        # For this project we consider only the first stroke
                        if len(strokes) > 0:
                            stroke = strokes[-1]
                            if mode == "enroll_sig":
                                save_signature(user_label, stroke)
                                status_msg = f"Signature enrolled for {user_label}"
                                mode = "idle"
                            else:
                                ok, val = verify_signature(user_label, stroke)
                                status_msg = f"Signature verify -> {'PASS' if ok else 'FAIL'} (dist={val:.3f})"
                                mode = "idle"
                    elif mode in ("enroll_rhythm","verify_rhythm"):
                        if len(rhythm_times) >= 2:
                            bits = quantize_intervals(rhythm_times)
                            if mode == "enroll_rhythm":
                                save_rhythm(user_label, bits, rhythm_times)
                                status_msg = f"Rhythm enrolled for {user_label} (bits={bits})"
                                mode = "idle"
                            else:
                                ok, h = verify_rhythm(user_label, rhythm_times)
                                status_msg = f"Rhythm verify -> {'PASS' if ok else 'FAIL'} (hamming={h})"
                                mode = "idle"
                        else:
                            status_msg = "Need at least two taps for rhythm."
                elif ev.key == pygame.K_SPACE:
                    # record rhythm time
                    rhythm_times.append(now())
                    status_msg = f"Tap count: {len(rhythm_times)}"
            elif ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    mx,my = ev.pos
                    if DRAW_RECT.collidepoint(mx,my) and mode in ("enroll_sig","verify_sig"):
                        drawing = True
                        current_stroke = [(mx,my)]
            elif ev.type == pygame.MOUSEMOTION:
                if drawing:
                    mx,my = ev.pos
                    if DRAW_RECT.collidepoint(mx,my):
                        current_stroke.append((mx,my))
            elif ev.type == pygame.MOUSEBUTTONUP:
                if ev.button == 1 and drawing:
                    drawing = False
                    if current_stroke:
                        strokes.append(current_stroke.copy())
                        current_stroke = []
        # draw status
        WIN.blit(FONT.render(status_msg, True, WHITE), (20, HEIGHT-30))
        pygame.display.update()
        clock.tick(60)
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    run()
