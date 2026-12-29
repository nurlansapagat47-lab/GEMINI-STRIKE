# main.py
import json
import math
import random
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager


WEAPON_CATALOG = [
    {"id": "ak47", "name": "AK-47 | Slate", "cost": 2700, "dmg": 36, "rpm": 600, "mag": 30, "spread": 0.045},
    {"id": "m4a4", "name": "M4A4 | Alloy", "cost": 3100, "dmg": 33, "rpm": 666, "mag": 30, "spread": 0.035},
    {"id": "awp", "name": "AWP | Graphite", "cost": 4750, "dmg": 115, "rpm": 55, "mag": 5, "spread": 0.005},
]

CASE_ITEMS = [
    ("AK-47 | Slate", "Classified", 0.08),
    ("M4A4 | Alloy", "Covert", 0.14),
    ("USP-S | Titanium", "Restricted", 0.21),
    ("Glock-18 | Carbon", "Mil-Spec", 0.32),
    ("AWP | Graphite", "Classified", 0.11),
]


class SaveStore:
    def __init__(self, path: Path):
        self.path = path
        self.data = self._load()

    def _default(self) -> dict:
        return {
            "credits": 4500,
            "owned_weapons": ["ak47"],
            "equipped_weapon": "ak47",
            "stattrak_kills": 0,
            "matches_played": 0,
            "wins": 0,
        }

    def _load(self) -> dict:
        if not self.path.exists():
            return self._default()
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            base = self._default()
            base.update(loaded)
            return base
        except Exception:
            return self._default()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")


class Bot:
    def __init__(self, bot_id: int, name: str, x: float, y: float):
        self.bot_id = bot_id
        self.name = name
        self.x = x
        self.y = y
        self.hp = 100
        self.alive = True
        self.fire_cd = random.uniform(0.6, 1.4)
        self.dir_angle = random.uniform(0, math.tau)
        self.dir_timer = random.uniform(0.5, 1.6)


class LobbyScreen(Screen):
    def __init__(self, store: SaveStore, on_start_match, **kwargs):
        super().__init__(**kwargs)
        self.store = store
        self.on_start_match = on_start_match

        root = BoxLayout(orientation="vertical", padding=18, spacing=12)

        header = BoxLayout(size_hint_y=None, height=64, spacing=10)
        self.title_lbl = Label(text="CS2 MOBILE PROTOTYPE", font_size="24sp", bold=True)
        self.meta_lbl = Label(text="", font_size="14sp", halign="right", valign="middle")
        header.add_widget(self.title_lbl)
        header.add_widget(self.meta_lbl)
        root.add_widget(header)

        self.status_lbl = Label(
            text="Ready for Dust-2D scrimmage",
            size_hint_y=None,
            height=42,
            font_size="16sp",
        )
        root.add_widget(self.status_lbl)

        shop_grid = GridLayout(cols=3, spacing=8, size_hint_y=None, height=96)
        for w in WEAPON_CATALOG:
            btn = Button(text=f"{w['id'].upper()}\n${w['cost']}", font_size="13sp")
            btn.bind(on_press=lambda _b, wid=w["id"]: self.buy_or_equip(wid))
            shop_grid.add_widget(btn)
        root.add_widget(shop_grid)

        actions = BoxLayout(size_hint_y=None, height=72, spacing=12)
        case_btn = Button(text="Open Case ($300)")
        case_btn.bind(on_press=self.open_case)
        play_btn = Button(text="PLAY MATCH", background_color=(0.15, 0.72, 0.38, 1))
        play_btn.bind(on_press=lambda _b: self.on_start_match())
        actions.add_widget(case_btn)
        actions.add_widget(play_btn)
        root.add_widget(actions)

        self.add_widget(root)
        self.refresh_ui()

    def on_pre_enter(self, *_args):
        self.refresh_ui()

    def refresh_ui(self):
        d = self.store.data
        eq = d["equipped_weapon"].upper()
        self.meta_lbl.text = (
            f"${d['credits']} | {eq} | ST:{d['stattrak_kills']} | W/M:{d['wins']}/{d['matches_played']}"
        )

    def buy_or_equip(self, weapon_id: str):
        d = self.store.data
        weapon = next(w for w in WEAPON_CATALOG if w["id"] == weapon_id)
        if weapon_id in d["owned_weapons"]:
            d["equipped_weapon"] = weapon_id
            self.status_lbl.text = f"Equipped {weapon['name']}"
        elif d["credits"] >= weapon["cost"]:
            d["credits"] -= weapon["cost"]
            d["owned_weapons"].append(weapon_id)
            d["equipped_weapon"] = weapon_id
            self.status_lbl.text = f"Bought & equipped {weapon['name']}"
        else:
            self.status_lbl.text = f"Not enough funds for {weapon['name']}"
        self.store.save()
        self.refresh_ui()

    def open_case(self, _btn):
        d = self.store.data
        if d["credits"] < 300:
            self.status_lbl.text = "Need $300 to open case"
            return
        d["credits"] -= 300
        skin_name, rarity, wear = random.choice(CASE_ITEMS)
        self.status_lbl.text = f"Unboxed: {skin_name} ({rarity}, {wear:.2f})"
        self.store.save()
        self.refresh_ui()


class MatchScreen(Screen):
    ARENA_W = 900.0
    ARENA_H = 540.0

    def __init__(self, store: SaveStore, on_exit_lobby, **kwargs):
        super().__init__(**kwargs)
        self.store = store
        self.on_exit_lobby = on_exit_lobby

        root = FloatLayout()

        self.hud_top = Label(
            text="",
            pos_hint={"x": 0.02, "top": 0.99},
            size_hint=(0.68, 0.08),
            halign="left",
            valign="top",
            font_size="15sp",
        )
        self.killfeed_lbl = Label(
            text="",
            pos_hint={"right": 0.98, "top": 0.99},
            size_hint=(0.30, 0.24),
            halign="right",
            valign="top",
            font_size="13sp",
        )
        self.hud_bottom = Label(
            text="",
            pos_hint={"x": 0.02, "y": 0.22},
            size_hint=(0.60, 0.07),
            halign="left",
            font_size="16sp",
        )
        root.add_widget(self.hud_top)
        root.add_widget(self.killfeed_lbl)
        root.add_widget(self.hud_bottom)

        dpad = GridLayout(cols=3, size_hint=(0.28, 0.22), pos_hint={"x": 0.02, "y": 0.02}, spacing=4)
        self.move_state = {"u": False, "d": False, "l": False, "r": False}

        def bind_dir(label: str, key: str):
            btn = Button(text=label)
            btn.bind(on_press=lambda _b: self.move_state.__setitem__(key, True))
            btn.bind(on_release=lambda _b: self.move_state.__setitem__(key, False))
            return btn

        dpad.add_widget(Label())
        dpad.add_widget(bind_dir("W", "u"))
        dpad.add_widget(Label())
        dpad.add_widget(bind_dir("A", "l"))
        dpad.add_widget(bind_dir("S", "d"))
        dpad.add_widget(bind_dir("D", "r"))
        root.add_widget(dpad)

        controls = BoxLayout(size_hint=(0.56, 0.14), pos_hint={"right": 0.98, "y": 0.04}, spacing=8)
        fire_btn = Button(text="FIRE", background_color=(0.85, 0.22, 0.22, 1))
        fire_btn.bind(on_press=lambda _b: self.fire_weapon())
        reload_btn = Button(text="RELOAD")
        reload_btn.bind(on_press=lambda _b: self.reload_weapon())
        c4_btn = Button(text="C4 / DEFUSE")
        c4_btn.bind(on_press=lambda _b: self.interact_c4())
        exit_btn = Button(text="LOBBY")
        exit_btn.bind(on_press=lambda _b: self.finish_match(won=False, aborted=True))

        controls.add_widget(fire_btn)
        controls.add_widget(reload_btn)
        controls.add_widget(c4_btn)
        controls.add_widget(exit_btn)
        root.add_widget(controls)

        self.add_widget(root)
        self.ev = None
        self.reset_match()

    def reset_match(self):
        w = self._current_weapon()
        self.round_num = 1
        self.score_ct = 0
        self.score_t = 0
        self.round_timer = 90.0
        self.c4_planted = False
        self.c4_timer = 35.0
        self.site_a = (690.0, 320.0, 95.0)

        self.player_x = 180.0
        self.player_y = 270.0
        self.player_hp = 100
        self.player_armor = 100
        self.ammo = w["mag"]
        self.reserve = w["mag"] * 3
        self.fire_cd = 0.0
        self.recoil_px = 0.0
        self.kills_this_match = 0
        self.killfeed = []
        self.tracers = []
        self.bots = self._spawn_bots()

    def _current_weapon(self) -> dict:
        wid = self.store.data.get("equipped_weapon", "ak47")
        return next((w for w in WEAPON_CATALOG if w["id"] == wid), WEAPON_CATALOG[0])

    def _spawn_bots(self) -> list:
        names = ["Phoenix", "Krakow", "Valkyrie", "Raptor"]
        coords = [(640, 140), (720, 260), (660, 410), (520, 290)]
        return [Bot(i + 1, names[i], coords[i][0], coords[i][1]) for i in range(4)]

    def on_enter(self, *_args):
        self.reset_match()
        self.ev = Clock.schedule_interval(self.tick, 1 / 30)

    def on_leave(self, *_args):
        if self.ev is not None:
            self.ev.cancel()
            self.ev = None

    def _push_killfeed(self, text: str):
        self.killfeed.append(text)
        self.killfeed = self.killfeed[-5:]

    def reload_weapon(self):
        w = self._current_weapon()
        needed = w["mag"] - self.ammo
        if needed <= 0 or self.reserve <= 0:
            return
        take = min(needed, self.reserve)
        self.ammo += take
        self.reserve -= take

    def interact_c4(self):
        dx = self.player_x - self.site_a[0]
        dy = self.player_y - self.site_a[1]
        if math.hypot(dx, dy) <= self.site_a[2] and not self.c4_planted:
            self.c4_planted = True
            self.c4_timer = 35.0
            self._push_killfeed("C4 planted at Site A")

    def _nearest_alive_bot(self):
        alive = [b for b in self.bots if b.alive]
        if not alive:
            return None
        return min(alive, key=lambda b: math.hypot(b.x - self.player_x, b.y - self.player_y))

    def fire_weapon(self):
        if self.fire_cd > 0 or self.player_hp <= 0:
            return
        if self.ammo <= 0:
            self.reload_weapon()
            return

        w = self._current_weapon()
        self.ammo -= 1
        self.fire_cd = 60.0 / w["rpm"]
        self.recoil_px = min(18.0, self.recoil_px + 4.5)

        target = self._nearest_alive_bot()
        if not target:
            return

        aim_angle = math.atan2(target.y - self.player_y, target.x - self.player_x)
        jitter = random.uniform(-w["spread"], w["spread"])
        shot_angle = aim_angle + jitter

        end_x = self.player_x + math.cos(shot_angle) * 780.0
        end_y = self.player_y + math.sin(shot_angle) * 780.0
        self.tracers.append((self.player_x, self.player_y, end_x, end_y, 0.14))

        dist_to_ray = abs(
            (end_y - self.player_y) * target.x
            - (end_x - self.player_x) * target.y
            + end_x * self.player_y
            - end_y * self.player_x
        ) / max(1.0, math.hypot(end_x - self.player_x, end_y - self.player_y))

        if dist_to_ray <= 24.0:
            hs = random.random() < 0.25
            dmg = int(w["dmg"] * (1.8 if hs else 1.0))
            target.hp -= dmg
            if target.hp <= 0:
                target.alive = False
                self.kills_this_match += 1
                self.store.data["stattrak_kills"] += 1
                self.store.data["credits"] += 250
                self.store.save()
                self._push_killfeed(f"You [x] {target.name}" + (" HS" if hs else ""))

    def tick(self, dt: float):
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.recoil_px = max(0.0, self.recoil_px - dt * 22.0)

        speed = 230.0
        vx = (1.0 if self.move_state["r"] else 0.0) - (1.0 if self.move_state["l"] else 0.0)
        vy = (1.0 if self.move_state["u"] else 0.0) - (1.0 if self.move_state["d"] else 0.0)
        if vx and vy:
            inv = 1.0 / math.sqrt(2.0)
            vx *= inv
            vy *= inv

        self.player_x = max(24.0, min(self.ARENA_W - 24.0, self.player_x + vx * speed * dt))
        self.player_y = max(24.0, min(self.ARENA_H - 24.0, self.player_y + vy * speed * dt))

        for b in self.bots:
            if not b.alive:
                continue
            b.dir_timer -= dt
            if b.dir_timer <= 0:
                b.dir_timer = random.uniform(0.6, 1.8)
                b.dir_angle = math.atan2(self.player_y - b.y, self.player_x - b.x) + random.uniform(-0.8, 0.8)
            b.x = max(40.0, min(self.ARENA_W - 40.0, b.x + math.cos(b.dir_angle) * 95.0 * dt))
            b.y = max(40.0, min(self.ARENA_H - 40.0, b.y + math.sin(b.dir_angle) * 95.0 * dt))

            b.fire_cd -= dt
            if b.fire_cd <= 0 and math.hypot(self.player_x - b.x, self.player_y - b.y) < 340.0:
                b.fire_cd = random.uniform(1.1, 2.1)
                if random.random() < 0.35:
                    dmg = random.randint(8, 16)
                    if self.player_armor > 0:
                        absorbed = min(self.player_armor, dmg * 0.4)
                        self.player_armor -= absorbed
                        dmg = int(dmg * 0.65)
                    self.player_hp = max(0, self.player_hp - dmg)

        self.tracers = [(x1, y1, x2, y2, t - dt) for (x1, y1, x2, y2, t) in self.tracers if t - dt > 0]

        if self.c4_planted:
            self.c4_timer -= dt
            if self.c4_timer <= 0:
                self.score_t += 1
                self._end_round("T")
                return
        else:
            self.round_timer -= dt
            if self.round_timer <= 0:
                self.score_ct += 1
                self._end_round("CT")
                return

        if all(not b.alive for b in self.bots):
            self.score_ct += 1
            self._end_round("CT")
            return
        if self.player_hp <= 0:
            self.score_t += 1
            self._end_round("T")
            return

        self._render_canvas()

    def _end_round(self, winner: str):
        self.store.data["credits"] += 1600 if winner == "CT" else 900
        self.store.save()
        if self.score_ct >= 5 or self.score_t >= 5:
            self.finish_match(won=(self.score_ct > self.score_t), aborted=False)
            return
        self.round_num += 1
        self.round_timer = 90.0
        self.c4_planted = False
        self.player_hp = 100
        self.player_armor = 100
        w = self._current_weapon()
        self.ammo = w["mag"]
        self.reserve = w["mag"] * 3
        self.bots = self._spawn_bots()
        self._push_killfeed(f"Round won by {winner}")

    def finish_match(self, won: bool, aborted: bool):
        if self.ev is not None:
            self.ev.cancel()
            self.ev = None
        if not aborted:
            self.store.data["matches_played"] += 1
            if won:
                self.store.data["wins"] += 1
            self.store.save()
        self.on_exit_lobby()

    def _render_canvas(self):
        w = self._current_weapon()
        timer_txt = (
            f"C4 {self.c4_timer:04.1f}s"
            if self.c4_planted
            else f"{int(max(0, self.round_timer)) // 60}:{int(max(0, self.round_timer)) % 60:02d}"
        )
        self.hud_top.text = f"CT {self.score_ct} : {self.score_t} T   |   R{self.round_num}   |   {timer_txt}"
        self.killfeed_lbl.text = "\n".join(self.killfeed)
        self.hud_bottom.text = (
            f"HP {self.player_hp}  ARM {self.player_armor}  |  {w['id'].upper()} {self.ammo}/{self.reserve}  |  ${self.store.data['credits']}"
        )

        self.canvas.before.clear()
        sx = Window.width / self.ARENA_W
        sy = Window.height / self.ARENA_H

        with self.canvas.before:
            Color(0.08, 0.10, 0.14, 1)
            Rectangle(pos=(0, 0), size=Window.size)

            Color(0.95, 0.55, 0.1, 0.18)
            Ellipse(
                pos=((self.site_a[0] - self.site_a[2]) * sx, (self.site_a[1] - self.site_a[2]) * sy),
                size=(self.site_a[2] * 2 * sx, self.site_a[2] * 2 * sy),
            )

            # Soft contact shadow under player
            Color(0.0, 0.0, 0.0, 0.45)
            Ellipse(pos=((self.player_x - 16) * sx, (self.player_y - 18) * sy), size=(32 * sx, 30 * sy))

            Color(0.2, 0.78, 1.0, 1)
            Ellipse(pos=((self.player_x - 14) * sx, (self.player_y - 14) * sy), size=(28 * sx, 28 * sy))

            for b in self.bots:
                if not b.alive:
                    continue
                Color(0.0, 0.0, 0.0, 0.45)
                Ellipse(pos=((b.x - 16) * sx, (b.y - 18) * sy), size=(32 * sx, 30 * sy))
                Color(0.96, 0.76, 0.18, 1)
                Ellipse(pos=((b.x - 14) * sx, (b.y - 14) * sy), size=(28 * sx, 28 * sy))

            Color(1.0, 0.92, 0.45, 0.9)
            for x1, y1, x2, y2, _t in self.tracers:
                Line(points=[x1 * sx, y1 * sy, x2 * sx, y2 * sy], width=2.0)

            cx, cy = Window.width * 0.5, Window.height * 0.5
            gap = 10.0 + self.recoil_px
            arm = 14.0
            Color(0.1, 1.0, 0.45, 0.9)
            Line(points=[cx - gap - arm, cy, cx - gap, cy], width=2)
            Line(points=[cx + gap, cy, cx + gap + arm, cy], width=2)
            Line(points=[cx, cy - gap - arm, cx, cy - gap], width=2)
            Line(points=[cx, cy + gap, cx, cy + gap + arm], width=2)

            rx, ry, rw = Window.width - 148, Window.height - 235, 126
            Color(0.05, 0.08, 0.12, 0.85)
            Rectangle(pos=(rx, ry), size=(rw, rw))
            Color(0.2, 0.78, 1.0, 1)
            Ellipse(
                pos=(rx + (self.player_x / self.ARENA_W) * rw - 4, ry + (self.player_y / self.ARENA_H) * rw - 4),
                size=(8, 8),
            )
            for b in self.bots:
                if b.alive:
                    Color(0.96, 0.76, 0.18, 1)
                    Ellipse(
                        pos=(rx + (b.x / self.ARENA_W) * rw - 4, ry + (b.y / self.ARENA_H) * rw - 4),
                        size=(8, 8),
                    )


class CS2MobileApp(App):
    def build(self):
        save_file = Path(self.user_data_dir) / "cs2_save.json"
        self.store = SaveStore(save_file)

        sm = ScreenManager()
        lobby = LobbyScreen(name="lobby", store=self.store, on_start_match=lambda: setattr(sm, "current", "match"))
        match = MatchScreen(name="match", store=self.store, on_exit_lobby=lambda: setattr(sm, "current", "lobby"))
        sm.add_widget(lobby)
        sm.add_widget(match)
        sm.current = "lobby"
        return sm


if __name__ == "__main__":
    CS2MobileApp().run()
