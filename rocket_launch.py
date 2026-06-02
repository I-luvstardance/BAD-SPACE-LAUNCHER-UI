import pygame
import random
import math
import sys

pygame.init()

info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("TOTALLY NORMAL ROCKET LAUNCHER v1.0")
clock = pygame.time.Clock()

# Colors
BG =     (8, 8, 20)
RED =    (255, 60, 60)
GREEN =  (60, 255, 100)
BLUE =   (40, 120, 255)
YELLOW = (255, 210, 50)
WHITE =  (240, 240, 255)
GRAY =   (90, 90, 110)
ORANGE = (255, 140, 30)
DARK =   (18, 18, 38)
PINK =   (255, 80, 200)
CYAN =   (50, 230, 230)
NEON_G = (0, 255, 120)
NEON_B = (0, 180, 255)
DIM =    (40, 40, 60)

S = WIDTH / 1600
def sc(x): return int(x * S)

font_title = pygame.font.SysFont("couriernew", sc(34), bold=True)
font_big =   pygame.font.SysFont("couriernew", sc(22), bold=True)
font_med =   pygame.font.SysFont("couriernew", sc(16))
font_small = pygame.font.SysFont("couriernew", sc(13))
font_tiny =  pygame.font.SysFont("couriernew", sc(11))

# ── GAME STATE ──────────────────────────────────────────
state = {
    "fuel": 50.0,          # needs 40-60
    "pressure": 50.0,      # needs 45-55 (slider inverted)
    "systems_go": False,   # "ABORT MISSION" button toggles this
    "switch_a": False,     # switch 1 – both must be ON
    "switch_b": False,     # switch 2
    "signal": 50.0,        # needs 48-52 (super twitchy)
    "signal_drift": 0.0,
    "launched": False,
    "explosion": False,
    "explosion_timer": 0,
    "message": "",
    "message_timer": 0,
    "fuel_dragging": False,
    "pressure_dragging": False,
    "signal_dragging": False,
    "fuel_drag_start": None,
    "fuel_val_at_drag": None,
    "signal_drag_start": None,
    "signal_val_at_drag": None,
    "rocket_y": HEIGHT - sc(130),
    "tick": 0,
    "stars": [(random.randint(0,WIDTH), random.randint(0,HEIGHT), random.random()) for _ in range(200)],
    "blink": 0,
    "warn_blink": 0,
}

# ── LAYOUT ──────────────────────────────────────────────
PX, PY, PW, PH = sc(40), sc(80), sc(860), sc(740)
RX = sc(1120)
RPX, RPY, RPW, RPH = sc(1000), sc(80), sc(560), HEIGHT - sc(160)

# Sliders
fsx, fsy, fsw = PX+sc(20), PY+sc(160), sc(620)
psx, psy, psw = PX+sc(20), PY+sc(280), sc(620)
ssx, ssy, ssw = PX+sc(20), PY+sc(400), sc(620)

def fhx(): return fsx + int((state["fuel"]/100)*fsw)
def phx(): return psx + int(((100-state["pressure"])/100)*psw)
def shx(): return ssx + int((state["signal"]/100)*ssw)

# Switches
SW_Y = PY + sc(500)
SW1 = pygame.Rect(PX+sc(20),  SW_Y, sc(110), sc(60))
SW2 = pygame.Rect(PX+sc(160), SW_Y, sc(110), sc(60))

# Buttons
BX, BY, BW, BH = PX+sc(20), PY+sc(610), sc(260), sc(55)
GAP = sc(20)
buttons = [
    {"rect": pygame.Rect(BX,        BY, BW, BH), "label": "ABORT MISSION",     "color": GREEN,  "action": "systems_toggle", "wobble":0, "hover":False},
    {"rect": pygame.Rect(BX+BW+GAP, BY, BW, BH), "label": "SYSTEMS GO",        "color": RED,    "action": "nothing",        "wobble":0, "hover":False},
    {"rect": pygame.Rect(BX,        BY+BH+GAP, BW, BH), "label": "LAUNCH !!!",  "color": GRAY,   "action": "nothing",        "wobble":0, "hover":False},
    {"rect": pygame.Rect(BX+BW+GAP, BY+BH+GAP, BW, BH), "label": "DO NOT PRESS","color": ORANGE, "action": "ignition",       "wobble":0, "hover":False},
    {"rect": pygame.Rect(BX, BY+2*(BH+GAP), sc(540), BH), "label": "EMERGENCY RESET (DO NOT USE)", "color": BLUE, "action": "reset", "wobble":0, "hover":False},
]

def set_msg(m):
    state["message"] = m
    state["message_timer"] = 220

def reset_game():
    state.update({"fuel":50.0,"pressure":50.0,"systems_go":False,
                  "switch_a":False,"switch_b":False,"signal":50.0,
                  "launched":False,"explosion":False,"explosion_timer":0,
                  "rocket_y": HEIGHT-sc(130)})
    set_msg("Reset... probably.")

def all_good():
    return (40<=state["fuel"]<=60 and
            45<=state["pressure"]<=55 and
            48<=state["signal"]<=52 and
            state["systems_go"] and
            state["switch_a"] and state["switch_b"])

def status_color(ok): return GREEN if ok else RED

def draw_panel(x,y,w,h,title=None,col=NEON_B):
    s = pygame.Surface((w,h), pygame.SRCALPHA)
    s.fill((10,12,28,210))
    screen.blit(s,(x,y))
    pygame.draw.rect(screen, col, (x,y,w,h), 2, border_radius=sc(6))
    l=sc(18)
    for cx,cy,dx,dy in [(x,y,1,1),(x+w,y,-1,1),(x,y+h,1,-1),(x+w,y+h,-1,-1)]:
        pygame.draw.line(screen,YELLOW,(cx,cy),(cx+dx*l,cy),2)
        pygame.draw.line(screen,YELLOW,(cx,cy),(cx,cy+dy*l),2)
    if title:
        t=font_tiny.render(f"[ {title} ]",True,col)
        screen.blit(t,(x+sc(8),y-sc(11)))

def draw_slider(x,y,w,val,label,col,hint):
    screen.blit(font_med.render(label,True,col),(x,y-sc(28)))
    pygame.draw.rect(screen,DIM,(x,y-sc(5),w,sc(10)),border_radius=sc(5))
    fw=int((val/100)*w)
    pygame.draw.rect(screen,col,(x,y-sc(5),fw,sc(10)),border_radius=sc(5))
    hx=x+fw
    pygame.draw.rect(screen,WHITE,(hx-sc(12),y-sc(14),sc(24),sc(28)),border_radius=sc(4))
    pygame.draw.rect(screen,col,(hx-sc(10),y-sc(12),sc(20),sc(24)),border_radius=sc(3))
    screen.blit(font_tiny.render(f"{val:.1f}%  {hint}",True,WHITE),(x,y+sc(16)))
    for i in range(0,101,10):
        tx=x+int(i/100*w)
        pygame.draw.line(screen,GRAY,(tx,y+sc(6)),(tx,y+sc(12)),1)

def draw_rocket(x,y,launching=False):
    if launching:
        for _ in range(14):
            fx=x+random.randint(-sc(14),sc(14))
            fy=y+sc(10)+random.randint(0,sc(55))
            pygame.draw.circle(screen,random.choice([RED,ORANGE,YELLOW,WHITE]),(fx,fy),random.randint(sc(4),sc(14)))
    pygame.draw.rect(screen,(160,165,195),(x-sc(16),y-sc(70),sc(32),sc(80)),border_radius=sc(4))
    for i in range(3):
        pygame.draw.rect(screen,(200,80,80),(x-sc(16),y-sc(60)+i*sc(22),sc(32),sc(8)))
    pygame.draw.polygon(screen,(220,90,90),[(x,y-sc(115)),(x-sc(16),y-sc(70)),(x+sc(16),y-sc(70))])
    pygame.draw.polygon(screen,(130,135,170),[(x-sc(16),y+sc(8)),(x-sc(34),y+sc(34)),(x-sc(16),y-sc(14))])
    pygame.draw.polygon(screen,(130,135,170),[(x+sc(16),y+sc(8)),(x+sc(34),y+sc(34)),(x+sc(16),y-sc(14))])
    pygame.draw.circle(screen,(20,30,50),(x,y-sc(46)),sc(10))
    pygame.draw.circle(screen,CYAN,(x,y-sc(46)),sc(9))
    pygame.draw.circle(screen,WHITE,(x-sc(3),y-sc(49)),sc(3))
    pygame.draw.line(screen,WHITE,(x+sc(5),y-sc(95)),(x+sc(5),y-sc(75)),1)
    pygame.draw.rect(screen,RED,(x+sc(5),y-sc(95),sc(14),sc(8)))

def draw_explosion(x,y,t):
    for i in range(30):
        angle=(i/30)*math.pi*2+t*0.1
        dist=t*sc(4)
        ex=int(x+math.cos(angle)*dist)
        ey=int(y+math.sin(angle)*dist)
        r=max(2,sc(18)-t//2)
        pygame.draw.circle(screen,random.choice([RED,ORANGE,YELLOW,WHITE,PINK]),(ex,ey),r)
    if t<20:
        pygame.draw.circle(screen,(255,200,100),(x,y),t*sc(6),2)

# ── MAIN LOOP ───────────────────────────────────────────
running = True
while running:
    state["tick"] += 1
    t = state["tick"]
    clock.tick(60)

    # Signal slowly drifts on its own
    state["signal_drift"] += random.uniform(-0.4, 0.4)
    state["signal_drift"] *= 0.92
    if not state["signal_dragging"]:
        state["signal"] = max(0, min(100, state["signal"] + state["signal_drift"] * 0.3))

    state["blink"] = (t//30)%2
    state["warn_blink"] = (t//15)%2

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit(); sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN and not state["launched"]:
            mx, my = event.pos

            # Fuel handle
            if pygame.Rect(fhx()-sc(12),fsy-sc(14),sc(24),sc(28)).collidepoint(mx,my):
                state["fuel_dragging"]=True; state["fuel_drag_start"]=mx; state["fuel_val_at_drag"]=state["fuel"]
            # Pressure handle
            if pygame.Rect(phx()-sc(12),psy-sc(14),sc(24),sc(28)).collidepoint(mx,my):
                state["pressure_dragging"]=True
            # Signal handle
            if pygame.Rect(shx()-sc(12),ssy-sc(14),sc(24),sc(28)).collidepoint(mx,my):
                state["signal_dragging"]=True; state["signal_drag_start"]=mx; state["signal_val_at_drag"]=state["signal"]

            # Switches
            if SW1.collidepoint(mx,my):
                state["switch_a"] = not state["switch_a"]
                set_msg("SWITCH A: " + ("ON" if state["switch_a"] else "OFF"))
            if SW2.collidepoint(mx,my):
                state["switch_b"] = not state["switch_b"]
                set_msg("SWITCH B: " + ("ON" if state["switch_b"] else "OFF"))

            for btn in buttons:
                if btn["rect"].collidepoint(mx,my):
                    btn["wobble"]=12
                    if btn["action"]=="systems_toggle":
                        state["systems_go"]=not state["systems_go"]
                        set_msg("*** SYSTEMS ARMED ***" if state["systems_go"] else "SYSTEMS DISARMED")
                    elif btn["action"]=="ignition":
                        if all_good():
                            state["launched"]=True
                            set_msg(">>> LAUNCH SUCCESSFUL! GODSPEED! <<<")
                        else:
                            state["explosion"]=True; state["explosion_timer"]=0
                            set_msg("!!! CATASTROPHIC FAILURE !!!")
                    elif btn["action"]=="reset":
                        reset_game()
                    else:
                        set_msg(random.choice(["ERROR: success.exe not found","BUTTON PRESSED. RESULT: NULL","404: FUNCTION NOT FOUND","NICE TRY.","THIS BUTTON IS DECORATIVE"]))

        if event.type == pygame.MOUSEBUTTONUP:
            state["fuel_dragging"]=state["pressure_dragging"]=state["signal_dragging"]=False
            state["fuel_drag_start"]=state["signal_drag_start"]=None

        if event.type == pygame.MOUSEMOTION:
            mx,my=event.pos
            if state["fuel_dragging"] and state["fuel_drag_start"]:
                d=(mx-state["fuel_drag_start"])*5
                state["fuel"]=max(0,min(100,state["fuel_val_at_drag"]+d/fsw*100))
            if state["pressure_dragging"]:
                rel=max(0,min(1,(mx-psx)/psw))
                state["pressure"]=(1-rel)*100
            if state["signal_dragging"] and state["signal_drag_start"]:
                d=(mx-state["signal_drag_start"])*8   # even twitchier
                state["signal"]=max(0,min(100,state["signal_val_at_drag"]+d/ssw*100))
            for btn in buttons:
                btn["hover"]=btn["rect"].collidepoint(mx,my)

    for btn in buttons:
        if btn["wobble"]>0:
            btn["wobble"]-=1
            btn["rect"].x+=random.randint(-2,2)
            btn["rect"].y+=random.randint(-2,2)

    if state["launched"]: state["rocket_y"]-=sc(5)
    if state["explosion"]:
        state["explosion_timer"]+=1
        if state["explosion_timer"]>90: state["explosion"]=False

    # ── DRAW ────────────────────────────────────────────
    screen.fill(BG)

    # Stars
    for sx,sy,br in state["stars"]:
        tw=0.5+0.5*math.sin(t*0.05+br*10)
        c=int(180*tw)
        pygame.draw.circle(screen,(c,c,c+30),(int(sx),int(sy)),1)

    # Scanlines
    for sy in range(0,HEIGHT,sc(4)):
        sl=pygame.Surface((WIDTH,1),pygame.SRCALPHA); sl.fill((0,0,0,25)); screen.blit(sl,(0,sy))

    # ── CONTROL PANEL ───────────────────────────────────
    draw_panel(PX,PY,PW,PH,"LAUNCH CONTROL SYSTEM // UNIT-7",NEON_B)

    title=font_title.render("ROCKET LAUNCH CONTROL",True,YELLOW)
    screen.blit(title,(PX+PW//2-title.get_width()//2, PY+sc(14)))
    if state["blink"]:
        sub=font_tiny.render("[ CERTIFIED SAFE v0.0.1-alpha-broken ]",True,GRAY)
        screen.blit(sub,(PX+PW//2-sub.get_width()//2, PY+sc(50)))

    # ── CHECKLIST (top right of panel, very visible) ────
    CX = PX + sc(670)
    CY = PY + sc(80)
    check_items = [
        ("Fuel 40-60%",      40<=state["fuel"]<=60),
        ("Pressure 45-55%",  45<=state["pressure"]<=55),
        ("Signal 48-52%",    48<=state["signal"]<=52),
        ("Switch A ON",      state["switch_a"]),
        ("Switch B ON",      state["switch_b"]),
        ('Press "ABORT"',    state["systems_go"]),
        ('Press "DO NOT PRESS"', False),
    ]
    cl=font_small.render("LAUNCH CHECKLIST",True,YELLOW)
    screen.blit(cl,(CX,CY-sc(22)))
    pygame.draw.line(screen,YELLOW,(CX,CY-sc(4)),(CX+sc(170),CY-sc(4)),1)
    for i,(label,done) in enumerate(check_items):
        col = GREEN if done else GRAY
        mark = "[X]" if done else "[ ]"
        txt = font_tiny.render(f"{mark} {label}", True, col)
        screen.blit(txt,(CX, CY+i*sc(22)))

    # ── SLIDERS ─────────────────────────────────────────
    # Fuel
    fc = status_color(40<=state["fuel"]<=60)
    draw_slider(fsx,fsy,fsw,state["fuel"],"COOLANT TEMP  (not fuel, ignore name)",fc,"← aim for middle-ish")
    # Pressure (display inverted value so number shown goes opposite direction)
    pc = status_color(45<=state["pressure"]<=55)
    draw_slider(psx,psy,psw,100-state["pressure"],"THRUST POWER  (inverted for 'safety')",pc,"← drag opposite way")
    # Signal (drifts on its own)
    sc2 = status_color(48<=state["signal"]<=52)
    draw_slider(ssx,ssy,ssw,state["signal"],"SIGNAL LOCK  (keeps moving, hold it still)",sc2,"← tiny sweet spot!")

    # ── SWITCHES ────────────────────────────────────────
    sw_lbl=font_med.render("ACTIVATION SWITCHES  (both must be ON)",True,CYAN)
    screen.blit(sw_lbl,(PX+sc(20),SW_Y-sc(26)))
    for sw_rect, is_on, name in [(SW1,state["switch_a"],"SW-A"),(SW2,state["switch_b"],"SW-B")]:
        col = GREEN if is_on else RED
        pygame.draw.rect(screen,DIM,sw_rect,border_radius=sc(8))
        pygame.draw.rect(screen,col,sw_rect,3,border_radius=sc(8))
        # toggle visual
        toggle_x = sw_rect.x+sc(70) if is_on else sw_rect.x+sc(10)
        pygame.draw.rect(screen,col,(toggle_x,sw_rect.y+sc(10),sc(30),sc(40)),border_radius=sc(6))
        lbl=font_tiny.render(name,True,col)
        screen.blit(lbl,(sw_rect.x+sw_rect.w//2-lbl.get_width()//2, sw_rect.y+sw_rect.h+sc(4)))
        st=font_tiny.render("ON" if is_on else "OFF",True,col)
        screen.blit(st,(sw_rect.x+sw_rect.w//2-st.get_width()//2,sw_rect.y+sw_rect.h+sc(16)))

    # ── BUTTONS ─────────────────────────────────────────
    for btn in buttons:
        r=btn["rect"]
        col=tuple(min(255,c+40) for c in btn["color"]) if btn["hover"] else btn["color"]
        if btn["hover"] or btn["wobble"]>0:
            gs=pygame.Surface((r.w+sc(20),r.h+sc(20)),pygame.SRCALPHA)
            pygame.draw.rect(gs,(*btn["color"],60),(sc(10),sc(10),r.w,r.h),border_radius=sc(8))
            screen.blit(gs,(r.x-sc(10),r.y-sc(10)))
        pygame.draw.rect(screen,DIM,r,border_radius=sc(6))
        pygame.draw.rect(screen,col,r,2,border_radius=sc(6))
        lbl=font_small.render(btn["label"],True,col)
        screen.blit(lbl,(r.x+r.w//2-lbl.get_width()//2,r.y+r.h//2-lbl.get_height()//2))

    # Systems status
    sc_col=GREEN if state["systems_go"] else (RED if state["warn_blink"] else GRAY)
    st_txt=font_big.render("SYSTEMS: [[ ARMED ]]" if state["systems_go"] else "SYSTEMS: [ STANDBY ]",True,sc_col)
    screen.blit(st_txt,(PX+sc(20),PY+PH-sc(36)))

    # ── ROCKET PANEL ────────────────────────────────────
    draw_panel(RPX,RPY,RPW,RPH,"LAUNCH PAD // CAM-01",NEON_G)
    ground_y=RPY+RPH-sc(50)
    pygame.draw.rect(screen,(30,55,30),(RPX,ground_y,RPW,sc(50)))
    pygame.draw.line(screen,NEON_G,(RPX,ground_y),(RPX+RPW,ground_y),1)
    pygame.draw.rect(screen,(70,70,90),(RX-sc(50),ground_y-sc(10),sc(100),sc(12)))

    clip=pygame.Rect(RPX,RPY,RPW,RPH-sc(50))
    screen.set_clip(clip)
    if state["explosion"] and state["explosion_timer"]<90:
        draw_explosion(RX,state["rocket_y"],state["explosion_timer"])
    elif not state["explosion"]:
        draw_rocket(RX,state["rocket_y"],state["launched"])
    screen.set_clip(None)

    # ── MESSAGE BAR ─────────────────────────────────────
    if state["message_timer"]>0:
        state["message_timer"]-=1
        bar=pygame.Surface((WIDTH,sc(44)),pygame.SRCALPHA); bar.fill((255,210,50,28)); screen.blit(bar,(0,HEIGHT-sc(50)))
        msg=font_med.render(state["message"],True,YELLOW)
        screen.blit(msg,(WIDTH//2-msg.get_width()//2,HEIGHT-sc(42)))

    esc=font_tiny.render("ESC to quit",True,(50,50,70))
    screen.blit(esc,(WIDTH-sc(90),HEIGHT-sc(18)))

    pygame.display.flip()

pygame.quit()
