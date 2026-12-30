"""Bộ luật của game. Mọi thay đổi dữ liệu đều đi qua `GameEngine.execute(command)`.

`command` và `Result` là dữ liệu JSON thuần, nên khi lên Multiplayer chỉ cần đặt
GameEngine ở máy chủ và gửi các gói tin này qua WebSocket.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from datetime import datetime

from . import barn, data, labyrinth, ranking
from .buddy import Buddy, Gladiator, Rival
from .errors import RuleError
from .mound import Night
from .party import Party, Social
from .poems import POEMS
from .verse import LATE, Verse, draw_line
from .state import Kiosk, Listing, PlayerState, Plot, fresh_runs
from .stats import PlayerStats


@dataclass
class Result:
    ok: bool
    message: str = ""
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"ok": self.ok, "message": self.message, "payload": self.payload}


class GameEngine:
    LIGHT = ("step", "pause", "dodge", "finish", "cheer", "ranks", "player_info")      # lệnh gửi liên tục khi ở trong trận chung hoặc chỉ hỏi thông tin, không đổi gì trong file lưu

    def __init__(self, state: PlayerState, clock=time.time, rng: random.Random | None = None, world=None):
        """`world`: nơi giữ các trận chung (arena.World), nhiều engine dùng chung một cái thì gặp nhau. Không có thì khu nào cũng đánh kiểu cũ, mỗi người một bầy quái."""
        self.state = state
        self.world, self.seat = world, None   # seat: chỗ của mình trong trận chung (arena.Player)
        self.tag = 0                          # số của mình trong làng, World phát
        self.party, self.social = Party(self), Social(self)      # tổ đội: ai cùng tổ thì vào chung một trận ở mỗi tầng tháp
        self._inside = False                  # lệnh đang chạy là do trận chung ra, không phải máy người chơi gửi tới
        self.clock = clock
        self.rng = rng or random.Random()
        self.events: list[dict] = []      # hàng đợi sự kiện gửi về client
        self.dirty = False                # có thay đổi chưa lưu
        self.stats = PlayerStats(state, lambda: self.clock(), self._emit, self._gain_exp)
        self.pk = False                   # đang bật PK; không lưu, mở game lên thì luôn tắt
        self._shelter_until = 0.0         # vừa thua PK: được che tới lúc nào
        self._cheer_at = -1e9             # lần cổ vũ gần nhất ở Đấu Trường, theo đồng hồ của trận
        self.cheats = False               # mở lệnh cheat và stat_test để thử game, không bật ở bản phát hành
        self._untested: dict | None = None    # chỉ số trước khi bấm thử, để trả lại nguyên vẹn
        self._trained_at = 0.0
        self._meal_at = 0.0               # lúc ăn tiếp được khi đang đánh
        self._asked: list[int] = []       # các câu đố đã hỏi, hỏi hết mới lặp lại
        self._exp_carry = 0               # phần EXP lẻ do IQ cộng thêm, để dành cho lần sau
        self._quiz: dict | None = None
        self._line: dict | None = None    # lần câu đang diễn ra
        self._full_traps = 0              # lần xem trước có mấy cái lợp đã đầy
        self._sky = (0, False)            # (lượt trời đã báo, đã nhắc lượt kế tiếp chưa)
        self._canh, self._canh_at, self._rest = None, None, 0.0      # (canh, có bùa không) đã báo; lần xem trước; phần Thể lực lẻ do bùa Dê hồi thêm
        self._pen_calls: set = set()      # các chuồng đã báo là có đồ chờ thu hoặc đang đói
        self._hunt: dict | None = None    # trận đánh ở một khu trong data.GROUNDS, một tầng Tàng Kinh Các hoặc Mê Cung
        self._maze_pass = 0               # tầng Mê Cung mà lệnh thử vừa cho vào thẳng
        self._herds = {key: [{"kind": kind, "hp": data.FOES[kind].hp, "back": 0.0} for kind in ground.foes] for key, ground in data.GROUNDS.items()}
        self._herd_line = 1                        # bầy ở Bãi Tre đang là của kênh nào
        self._commands = {
            "set_name": self._set_name, "equip": self._equip, "buy": self._buy,
            "sell": self._sell, "use": self._use, "plant": self._plant,
            "water": self._water, "fertilize": self._fertilize, "harvest": self._harvest,
            "pen_build": self._pen_build, "pen_buy": self._pen_buy, "pen_feed": self._pen_feed,
            "pen_collect": self._pen_collect, "pen_sell": self._pen_sell,
            "buy_plot": self._buy_plot, "craft": self._craft,
            "kiosk_rent": self._kiosk_rent, "kiosk_list": self._kiosk_list, "kiosk_stock": self._kiosk_stock,
            "kiosk_unlist": self._kiosk_unlist, "kiosk_collect": self._kiosk_collect,
            "quiz_start": self._quiz_start, "quiz_answer": self._quiz_answer,
            "fish_cast": self._fish_cast, "fish_pull": self._fish_pull, "fish_stop": self._fish_stop,
            "trap_set": self._trap_set, "trap_lift": self._trap_lift, "boat_buy": self._boat_buy,
            "attack": self._attack, "strike": self._strike, "hurt": self._hurt, "forge": self._forge,
            "pet_strike": self._pet_strike,
            "pet_skill": self._pet_skill,
            "pet_feed": self._pet_feed,
            "pet_hurt": self._pet_hurt,
            "pet_evolve": self._pet_evolve,
            "pk": self._pk, "bout": self._bout, "bout_bots": self._bout_bots, "cheer": self._cheer,
            "step": self._step, "pause": self._pause, "dodge": self._dodge, "finish": self._finish,
            "cast": self._cast, "learn": self._learn, "art_slot": self._art_slot,
            "train": self._train, "ranks": self._ranks, "boar": self._boar, "stat_test": self._stat_test, "cheat": self._cheat,
            "quest_claim": self._quest_claim, "quest_bonus": self._quest_bonus, "active_pick": self._active_pick, "sign_buy": self._sign_buy,
            "contribute": self._contribute, "pick": self._pick, "book_claim": self._book_claim, "title": self._title,
            "travel": self._travel, "climb": self._climb, "tower_pick": self._tower_pick,
            "maze_gate": self._maze_gate, "maze_pick": self._maze_pick,
            "mound_step": self._mound_step, "mound_charm": self._mound_charm, "mound_hit": self._mound_hit, "goma_pick": self._goma_pick,
            "verse_ask": self._verse_ask, "phutu_pick": self._phutu_pick,
            "secret_enter": self._secret_enter, "secret_open": self._secret_open, "secret_leave": self._secret_leave, "channel": self._channel, "setting": self._setting,
        }
        self._commands |= {key: lambda cmd, run=run: Result(*run(cmd)) for key, run in self.social.commands.items()}
        self._give_level_clothes()
        self.dirty = self.stats.start_profile() or self.dirty
        self.stats.refresh_ranks()
        self.tick()

    # ================================================== cổng vào
    def execute(self, command: dict) -> Result:
        handler = self._commands.get(command.get("type"))
        if handler is None:
            return Result(False, "Lệnh không tồn tại.")
        light = command["type"] in self.LIGHT
        if not light:
            self.tick()
        try:
            result = handler(command)
        except RuleError as error:
            return Result(False, str(error))
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            return Result(False, "Dữ liệu lệnh không hợp lệ.")
        if light:
            return result
        self.stats.refresh_ranks()
        self.dirty = True
        return result

    def tick(self) -> None:
        """Cập nhật mọi thứ phụ thuộc thời gian (nhiệm vụ ngày, NPC mua hàng)."""
        now = self.clock()
        self._refresh_quests(now)
        self._refresh_active(now)
        self._refresh_tower(now)
        self._refresh_maze(now)
        for index, kiosk in enumerate(self.state.kiosks):
            self._run_kiosk(index, kiosk, now)
        self._one_kiosk(now)
        full = sum(trap["ready_at"] <= now for trap in self.state.traps)
        if full > self._full_traps:                      # vừa đầy thêm lợp, kể cả lúc tắt game
            self._emit("traps_full", count=full)
        self._full_traps = full
        self._run_sky(now)
        self._run_pens(now, self._run_signs(now))
        if self._hunt and not self.fight:                 # trận chung tự lo quái hồi sinh và thú cưng tỉnh dậy
            if not self._hunt["floor"] and not self._hunt["maze"] and not self._hunt["night"] and not self._hunt["verse"]:       # quái trong phó bản không hồi sinh
                self._revive_foes(now)
            self._wake_pet(now)

    def drain_events(self) -> list[dict]:
        events, self.events = self.events, []
        return events

    def _emit(self, kind: str, **info) -> None:
        self.events.append({"kind": kind, **info})

    # ================================================== tiện ích nội bộ
    @staticmethod
    def _need_int(value, low: int, high: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise RuleError("Số lượng không hợp lệ.")
        return value

    @staticmethod
    def _item(item_id) -> data.Item:
        item = data.ITEMS.get(item_id) if isinstance(item_id, str) else None
        if item is None:
            raise RuleError("Vật phẩm không tồn tại.")
        return item

    def _plot(self, index) -> Plot:
        if isinstance(index, bool) or not isinstance(index, int) \
                or not 0 <= index < len(self.state.plots):
            raise RuleError("Ô đất này chưa được mở.")
        return self.state.plots[index]

    def _kiosk(self, index, need_rented=True) -> Kiosk:
        index = self._need_int(index, 0, data.KIOSK_COUNT - 1)
        kiosk = self.state.kiosks[index]
        if need_rented and not kiosk.rented:
            raise RuleError("Bạn chưa thuê sạp này.")
        return kiosk

    def _add_item(self, item_id: str, amount: int) -> None:
        self.state.inventory[item_id] = self.state.count(item_id) + amount

    def _take_item(self, item_id: str, amount: int) -> None:
        have = self.state.count(item_id)
        if have < amount:
            raise RuleError(f"Không đủ {data.ITEMS[item_id].name}.")
        if have == amount:
            self.state.inventory.pop(item_id, None)
        else:
            self.state.inventory[item_id] = have - amount

    def _pay(self, thoc=0, gold=0) -> None:
        if self.state.thoc < thoc:
            raise RuleError(f"Không đủ Thóc (cần {data.fmt_money(thoc)}).")
        if self.state.gold < gold:
            raise RuleError(f"Không đủ Gold (cần {data.fmt_money(gold)}).")
        self.state.thoc -= thoc
        self.state.gold -= gold

    def _need_stamina(self, amount: int) -> None:
        """Kiểm tra trước khi đụng tới dữ liệu; việc trừ do stats.consume_stamina làm sau cùng."""
        if self.stats.stamina < amount:
            raise RuleError(f"Không đủ Thể lực (cần {amount}). Nghỉ một lát hoặc ăn gì đó nhé!")

    def _gain_exp(self, amount: int) -> int:
        """Cộng EXP đã nhân theo IQ, trả về số thực nhận."""
        state, unit = self.state, data.IQ_EXP[0]
        gained, self._exp_carry = divmod(round(amount * (unit + self.stats.iq_points) * (1 + self.stats.boon("rong"))) + self._exp_carry, unit)
        if state.level >= data.MAX_LEVEL:
            return gained
        state.exp += gained
        while state.level < data.MAX_LEVEL and state.exp >= data.exp_to_next(state.level):
            state.exp -= data.exp_to_next(state.level)
            state.level += 1
            self.stats.level_up()
            thoc, gold = data.levelup_reward(state.level)
            state.thoc += thoc
            state.gold += gold
            gifts = data.LEVEL_GIFTS.get(state.level, {})
            for item_id, amount in gifts.items():
                if data.ITEMS[item_id].kind != "cosmetic":
                    self._add_item(item_id, amount)
            self._give_level_clothes()
            self._emit("level_up", level=state.level, thoc=thoc, gold=gold, gifts=dict(gifts))
        if state.level >= data.MAX_LEVEL:
            state.exp = 0
        return gained

    def _give_level_clothes(self) -> None:
        """Trao đồ quà của mọi cấp đã đạt; file lưu từ bản cũ cũng nhận đủ."""
        for level, gifts in data.LEVEL_GIFTS.items():
            for item_id in gifts:
                if level <= self.state.level and data.ITEMS[item_id].kind == "cosmetic" \
                        and item_id not in self.state.wardrobe:
                    self.state.wardrobe.append(item_id)
                    self.dirty = True

    # ================================================== nhân vật
    def _set_name(self, cmd) -> Result:
        name = cmd["name"].strip()
        if not data.NAME_MIN <= len(name) <= data.NAME_MAX or not name.isprintable():
            raise RuleError(f"Tên phải dài {data.NAME_MIN}-{data.NAME_MAX} ký tự.")
        self.state.name = name
        self.stats.start_profile()
        return Result(True, f"Chào mừng {name} đến với làng quê!")

    def _equip(self, cmd) -> Result:
        slot, item_id = cmd["slot"], cmd.get("item", "")
        if slot not in data.SLOTS:
            raise RuleError("Vị trí trang phục không hợp lệ.")
        if item_id == "":
            self.state.equipped[slot] = ""
            return Result(True, "Đã tháo.")
        item = self._item(item_id)
        if item.slot != slot or item_id not in self.state.wardrobe:
            raise RuleError("Bạn chưa có món này.")
        worn = self.state.equipped
        worn[slot] = item_id
        note = ""
        if item.full and worn["bottom"]:               # áo liền quần và quần rời không mặc chung
            note, worn["bottom"] = " Đã cởi quần rời.", ""
        elif slot == "bottom" and worn["outfit"] and data.ITEMS[worn["outfit"]].full:
            note, worn["outfit"] = " Đã cởi áo liền quần.", ""
        return Result(True, f"Đã mặc {item.name}.{note}")

    # ================================================== mua bán
    def _buy(self, cmd) -> Result:
        item = self._item(cmd["item"])
        qty = self._need_int(cmd.get("qty", 1), 1, 999)
        if not item.buy_thoc and not item.buy_gold:
            raise RuleError("Tiệm không bán món này.")
        if self.state.level < item.level:
            raise RuleError(f"Cần đạt cấp {item.level} để mua.")
        if item.kind == "cosmetic":
            if item.id in self.state.wardrobe:
                raise RuleError("Bạn đã có món này rồi.")
            self._pay(item.buy_thoc, item.buy_gold)
            self.state.wardrobe.append(item.id)
            return Result(True, f"Đã mua {item.name}. Vào Menu > Túi đồ > Thời trang để mặc.")
        self._pay(item.buy_thoc * qty, item.buy_gold * qty)
        self._add_item(item.id, qty)
        return Result(True, f"Đã mua {qty} {item.name}.")

    def _sell(self, cmd) -> Result:
        item = self._item(cmd["item"])
        qty = self._need_int(cmd.get("qty", 1), 1, 999999)
        if not item.tradable:
            raise RuleError("Món này không bán được.")
        self._take_item(item.id, qty)
        money = self.shop_price(item.id) * qty
        self.state.thoc += money
        return Result(True, f"Bán {qty} {item.name}, nhận {data.fmt_money(money)} Thóc.")

    @staticmethod
    def shop_price(item_id: str) -> int:
        return max(1, int(data.ITEMS[item_id].value * data.SHOP_SELL_RATE))

    def _use(self, cmd) -> Result:
        item = self._item(cmd["item"])
        if item.kind != "consumable" or not item.exp:
            raise RuleError("Phân bón chỉ dùng được trên ô đất đang có cây."
                            if item.id in data.FERTILIZERS else "Món này không dùng trực tiếp được.")
        if self.fight and self.fight.heated:
            raise RuleError("Đang đánh nhau, không ăn được đâu.")
        wait = self._meal_wait() if self._hunt else 0
        if wait > 0.05:
            raise RuleError(f"Vừa ăn xong, {data.fmt_time(wait)} nữa mới ăn tiếp được.")
        self._take_item(item.id, 1)
        exp = self._gain_exp(item.exp)
        rest = self.stats.recover_stamina(item.heal)
        if not self._hunt:
            return Result(True, f"Dùng {item.name}: +{exp} EXP" + (f", +{rest} Thể lực." if rest else "."))
        top = data.max_hp(self.state.level)
        gain = min(item.heal * data.HUNT_HEAL, top - self._hunt["hp"])
        self._hunt["hp"] += gain
        self._meal_at = self.clock() + data.MEAL_SECONDS
        return Result(True, f"Ăn {item.name}: +{gain} máu, +{exp} EXP.", {"hp": self._hunt["hp"], "heal": gain, "wait": data.MEAL_SECONDS})

    def _meal_wait(self) -> float:
        """Còn mấy giây mới ăn tiếp được; đồng hồ máy chỉnh lùi cũng không kẹt."""
        return max(0.0, min(self._meal_at - self.clock(), data.MEAL_SECONDS))

    # ================================================== trồng trọt
    def _run_sky(self, now: float) -> None:
        """Mưa tưới giúp các ô khô (tắt game vẫn tính), báo khi đổi trời và khi sắp tới trời gây biến dị."""
        shift, wet = self.state.sky_shift, []
        for index, plot in enumerate(self.state.plots):
            fell = data.rain_since(plot.planted_at + shift, now + shift) if plot.status(now) == "dry" else None
            if fell is not None:
                self._soak_plot(plot, fell - shift)
                wet.append(index)
        if wet:
            self.dirty = True
            self._emit("rain", plots=wet)
        turn = int((now + shift) // data.SKY_SECONDS)
        (sky, left), (after, _wait) = self.stats.skies(2)
        if turn != self._sky[0]:
            if self._sky[0]:                               # vừa mở game thì thôi, khung thời tiết đã ghi rồi
                self._emit("sky", sky=sky.id)
            self._sky = (turn, False)
        if after.word and left <= data.SKY_SOON and not self._sky[1]:
            self._sky = (turn, True)
            self._emit("sky_soon", sky=after.id, left=left)

    def _soak_plot(self, plot: Plot, when: float) -> float:
        """Ô này có nước từ lúc `when`. Trả về số giây cây cần để chín."""
        seconds = data.CROPS[plot.crop].grow_seconds * self.stats.get_work_speed_multiplier()
        plot.watered_at, plot.ready_at = when, when + seconds
        self._progress("water", plot.crop)
        return seconds

    def _plant(self, cmd) -> Result:
        plot = self._plot(cmd["plot"])
        crop_id = data.SEED_TO_CROP.get(cmd["seed"])
        if crop_id is None:
            raise RuleError("Đây không phải hạt giống.")
        if plot.crop:
            raise RuleError("Ô đất này đang có cây.")
        crop = data.CROPS[crop_id]
        if self.state.level < crop.level:
            raise RuleError(f"Cần đạt cấp {crop.level} để trồng {crop.name}.")
        self._need_stamina(data.STAMINA_COST["plant"])
        self._take_item(crop.seed, 1)
        self.stats.consume_stamina(data.STAMINA_COST["plant"])
        plot.clear()
        plot.crop, plot.planted_at = crop_id, self.clock()
        self._progress("plant", crop_id)
        return Result(True, f"Đã gieo {crop.name}. " + ("Mưa đang tưới giúp bạn!" if self.stats.skies(1)[0][0].rain else "Nhớ tưới nước để cây lớn!"))

    def _water(self, cmd) -> Result:
        """Tưới một ô. Có Giếng làng thì tưới thêm các ô khô trong `more`, client xếp sẵn từ gần tới xa."""
        now, chosen = self.clock(), [cmd["plot"]]
        if self._plot(chosen[0]).status(now) != "dry":
            raise RuleError("Ô đất này không cần tưới.")
        for index in cmd.get("more", ()) if "gieng" in self.state.built else ():
            if len(chosen) < data.WELL_PLOTS and index not in chosen and self._plot(index).status(now) == "dry":
                chosen.append(index)
        for index in chosen:
            seconds = self._soak_plot(self._plot(index), now)
        note = f"Đã tưới {len(chosen)} ô đất." if len(chosen) > 1 else f"Đã tưới. {data.CROPS[self._plot(chosen[0]).crop].name} chín sau {data.fmt_time(seconds)}."
        return Result(True, note, {"plots": chosen})

    def _fertilize(self, cmd) -> Result:
        plot = self._plot(cmd["plot"])
        now = self.clock()
        if plot.status(now) != "growing":
            raise RuleError("Chỉ bón phân cho cây đang lớn.")
        kind = cmd.get("item", "phan_bon")
        cut = data.FERTILIZERS[kind]
        self._take_item(kind, 1)
        plot.ready_at = now + plot.remaining(now) * (1 - cut)
        if cut >= 1:
            return Result(True, f"{data.CROPS[plot.crop].name} chín ngay rồi, thu hoạch thôi!")
        return Result(True, f"Bón phân xong, còn {data.fmt_time(plot.remaining(now))}.")

    def _harvest(self, cmd) -> Result:
        plot = self._plot(cmd["plot"])
        if plot.status(self.clock()) != "ready":
            raise RuleError("Cây chưa chín.")
        crop = data.CROPS[plot.crop]
        amount, sky = self.rng.randint(crop.yield_min, crop.yield_max), self.stats.mutation(plot)
        if more := self.stats.boon("trau"):               # phần lẻ thì gieo xúc xắc, để cây ra ít trái cũng được hưởng đúng tỉ lệ
            amount += int(amount * more + self.rng.random())
        item = f"{crop.produce}_{sky}" if sky else crop.produce
        fresh = bool(sky) and item not in self.state.crop_log
        if sky:
            self.state.crop_log[item] = self.state.crop_log.get(item, 0) + 1
        plot.clear()
        self._add_item(item, amount)
        exp = self._gain_exp(crop.exp)
        self._progress("harvest", crop.id)
        return Result(True, f"+{amount} {data.ITEMS[item].name}, +{exp} EXP",
                      {"item": item, "amount": amount, "exp": exp, "sky": sky, "new": fresh})

    def _buy_plot(self, cmd) -> Result:
        owned = len(self.state.plots)
        if owned >= data.MAX_PLOTS:
            raise RuleError("Bạn đã mở hết đất của nông trại.")
        self._pay(thoc=data.plot_price(owned))
        self.state.plots.append(Plot())
        return Result(True, f"Đã mở ô đất thứ {owned + 1}!")

    # ================================================== chuồng trại
    def _run_pens(self, now: float, boost: float) -> None:
        """Đàn vật nuôi sống tiếp tới lúc này; chuồng nào vừa có đồ để thu hoặc vừa đói thì báo một lần."""
        calls = set()
        for key, animals in self.state.pens.items():
            barn.settle(animals, now, boost)
            if any(animal["ready"] or barn.for_sale(animal) for animal in animals):
                calls.add((key, "ready"))
            if any(map(barn.hungry, animals)):
                calls.add((key, "hungry"))
        fresh = calls - self._pen_calls
        if fresh:
            self._emit("pens", **{word: [key for key in data.PENS if (key, word) in fresh] for word in ("ready", "hungry")})
        self._pen_calls = calls

    def _pen(self, key) -> list:
        if not isinstance(key, str) or key not in data.PENS:
            raise RuleError("Không có chuồng này.")
        if key not in self.state.pens:
            raise RuleError(f"Bạn chưa dựng {data.PENS[key].name}.")
        return self.state.pens[key]

    def _pen_build(self, cmd) -> Result:
        pen = data.PENS[cmd["pen"]]
        if pen.id in self.state.pens:
            raise RuleError("Chuồng này dựng rồi.")
        need = min(kind.level for kind in data.LIVESTOCK.values() if kind.pen == pen.id)
        if self.state.level < need:
            raise RuleError(f"Cần đạt cấp {need} để dựng {pen.name}.")
        self._pay(thoc=pen.thoc)
        self.state.pens[pen.id] = []
        return Result(True, f"Đã dựng {pen.name}, nuôi được {pen.room} con!")

    def _pen_buy(self, cmd) -> Result:
        kind = data.LIVESTOCK[cmd["animal"]]
        animals = self._pen(kind.pen)
        if self.state.level < kind.level:
            raise RuleError(f"Cần đạt cấp {kind.level} để nuôi {kind.name}.")
        if len(animals) >= data.PENS[kind.pen].room:
            raise RuleError(f"{data.PENS[kind.pen].name} đã chật chỗ.")
        self._pay(thoc=kind.thoc)
        animals.append(barn.newborn(kind.id, self.clock()))
        self._pen_calls.add((kind.pen, "hungry"))        # vừa mua xong thì ai cũng biết là nó đang đói
        return Result(True, f"Đã mua một con {kind.name} giống. Cho ăn thì nó mới lớn nhé!")

    def _pen_feed(self, cmd) -> Result:
        """Cho cả chuồng ăn, hoặc một con nếu có `index`. Lúc nào cũng gắp cho con đói nhất trước."""
        animals = self._pen(cmd["pen"])
        if cmd.get("index") is not None:
            animals = [animals[self._need_int(cmd["index"], 0, len(animals) - 1)]]
        if not any(map(barn.spare_meals, animals)):
            raise RuleError("Chưa con nào cần ăn thêm.")
        eaten, short = {}, set()
        while True:
            waiting = [animal for animal in animals if barn.spare_meals(animal) and data.LIVESTOCK[animal["kind"]].food not in short]
            if not waiting:
                break
            animal = min(waiting, key=lambda entry: entry["fed"])
            kind = data.LIVESTOCK[animal["kind"]]
            if self.state.count(kind.food) < kind.bite:
                short.add(kind.food)
                continue
            self._take_item(kind.food, kind.bite)
            eaten[kind.food] = eaten.get(kind.food, 0) + kind.bite
            animal["fed"] += kind.meal
        lack = " và ".join(data.ITEMS[key].name for key in data.ITEMS if key in short)
        if not eaten:
            raise RuleError(f"Trong túi không đủ {lack} cho một phần ăn.")
        used = ", ".join(f"{count} {data.ITEMS[key].name}" for key, count in eaten.items())
        return Result(True, f"Đã cho ăn hết {used}." + (f" Còn thiếu {lack}." if lack else ""), {"eaten": eaten, "short": sorted(short)})

    def _pen_collect(self, cmd) -> Result:
        got, exp = {}, 0
        for animal in self._pen(cmd["pen"]):
            kind, ready = data.LIVESTOCK[animal["kind"]], animal["ready"]
            if not ready:
                continue
            fine = sum(self.rng.random() < data.FINE_ODDS for _ in range(animal["fine"]))
            for item, count in ((kind.gives, ready - fine), (data.FINE_EGG, fine)):
                if count:
                    got[item] = got.get(item, 0) + count
            exp += kind.exp * ready // kind.amount
            animal["ready"] = animal["fine"] = 0
        if not got:
            raise RuleError("Chưa có gì để thu.")
        for item, count in got.items():
            self._add_item(item, count)
        exp = self._gain_exp(exp)
        words = ", ".join(f"+{count} {data.ITEMS[item].name}" for item, count in got.items())
        return Result(True, f"{words}, +{exp} EXP", {"items": got, "exp": exp})

    def _pen_sell(self, cmd) -> Result:
        """Bán một con. Trứng, sữa nó đã cho thì vào túi luôn."""
        animals = self._pen(cmd["pen"])
        animal = animals[self._need_int(cmd["index"], 0, len(animals) - 1)]
        if cmd.get("animal", animal["kind"]) != animal["kind"]:
            raise RuleError("Con này vừa đổi chỗ, bạn chọn lại nhé.")
        kind, money, done = data.LIVESTOCK[animal["kind"]], barn.price(animal), barn.for_sale(animal)
        if animal["ready"]:
            self._add_item(kind.gives, animal["ready"])
        animals.remove(animal)
        self.state.thoc += money
        exp = self._gain_exp(kind.exp) if done else 0
        return Result(True, f"Bán {kind.name if barn.grown(animal) else kind.baby}, nhận {data.fmt_money(money)} Thóc" + (f", +{exp} EXP." if exp else "."),
                      {"thoc": money, "exp": exp})

    # ================================================== chế tạo
    def _craft(self, cmd) -> Result:
        recipe = data.RECIPES[cmd["recipe"]]
        times = self._need_int(cmd.get("times", 1), 1, 99)
        item = data.ITEMS[recipe.result]
        if self.state.level < recipe.level:
            raise RuleError(f"Cần đạt cấp {recipe.level}.")
        if item.kind == "cosmetic":
            times = 1
            if item.id in self.state.wardrobe:
                raise RuleError("Bạn đã có món này rồi.")
        for need, amount in recipe.needs.items():
            if self.state.count(need) < amount * times:
                raise RuleError(f"Không đủ {data.ITEMS[need].name}.")
        self._need_stamina(data.STAMINA_COST["craft"] * times)
        self._pay(thoc=self.stats.get_equipment_cost(recipe.thoc) if item.kind == "cosmetic" else recipe.thoc * times)
        self.stats.consume_stamina(data.STAMINA_COST["craft"] * times)
        for need, amount in recipe.needs.items():
            self._take_item(need, amount * times)
        if item.kind == "cosmetic":
            self.state.wardrobe.append(item.id)
            self.state.crafted += 1
        else:
            self._add_item(item.id, recipe.amount * times)
            if item.exp:
                self.state.cooked[item.id] = self.state.cooked.get(item.id, 0) + recipe.amount * times
        self._gain_exp(recipe.exp * times)
        self._progress("craft", recipe.id, times)
        return Result(True, f"Chế tạo thành công {recipe.amount * times} {item.name}!")

    # ================================================== dựng lại làng, Sổ làng
    def _contribute(self, cmd) -> Result:
        """Góp `qty` món `item` ("thoc" là tiền) cho công trình đang làm; không ghi `item` thì góp hết nguyên liệu đang có."""
        state, project = self.state, self.state.project
        if state.real_built is not None:
            raise RuleError("Đang xem thử làng. Gõ /langmoi lần nữa để trở lại rồi góp tiếp nhé.")
        if project is None or cmd["project"] != project.id:
            raise RuleError("Công trình này đã dựng xong rồi." if cmd["project"] in state.built else "Chưa tới lượt công trình này.")
        if state.level < project.level:
            raise RuleError(f"Cần đạt cấp {project.level} để góp sức dựng {project.name}.")
        left = {key: need - state.given.get(key, 0) for key, need in project.wants.items() if need > state.given.get(key, 0)}
        key = cmd.get("item")
        if key is None:
            gifts = {entry: min(need, state.count(entry)) for entry, need in left.items() if entry != "thoc" and state.count(entry)}
            if not gifts:
                raise RuleError("Trong túi chưa có món nào công trình còn thiếu.")
        else:
            if key not in left:
                raise RuleError("Món này góp đủ rồi." if key in project.wants else "Công trình này không cần món đó.")
            gifts = {key: self._need_int(cmd["qty"], 1, left[key])}
        for entry, count in gifts.items():
            if entry == "thoc":
                self._pay(thoc=count)
            else:
                self._take_item(entry, count)
            state.given[entry] = state.given.get(entry, 0) + count
        words = ", ".join(f"{data.fmt_money(count)} {'Thóc' if entry == 'thoc' else data.ITEMS[entry].name}" for entry, count in gifts.items())
        if any(state.given.get(entry, 0) < need for entry, need in project.wants.items()):
            return Result(True, f"Đã góp {words}.", {"given": gifts, "built": ""})
        state.built.append(project.id)
        state.given, state.orchard = {}, [0.0] * data.ORCHARD_TREES
        state.gold += project.gold
        exp = self._gain_exp(project.exp)
        return Result(True, f"{project.name} đã dựng xong!", {"given": gifts, "built": project.id, "exp": exp, "gold": project.gold})

    def _pick(self, cmd) -> Result:
        """Hái một cây ở Vườn Quýt."""
        index = self._need_int(cmd["tree"], 0, data.ORCHARD_TREES - 1)
        if "vuon_quyt" not in self.state.built:
            raise RuleError(f"Cây cằn hết rồi. Nói chuyện với {data.NPCS['ba_ho'].name} để dựng lại vườn nhé.")
        if self.state.map_id != "orchard":
            raise RuleError("Hãy tới Vườn Quýt để hái.")
        wait = self.stats.tree_wait(index)
        if wait:
            raise RuleError(f"Cây này còn {data.fmt_time(wait)} nữa mới có trái.")
        self.state.orchard[index] = self.clock() + data.ORCHARD_SECONDS
        self._add_item("quyt", data.ORCHARD_FRUIT)
        return Result(True, f"+{data.ORCHARD_FRUIT} {data.ITEMS['quyt'].name}", {"amount": data.ORCHARD_FRUIT})

    def _book_claim(self, cmd) -> Result:
        """Nhận quà của mốc kế tiếp trong một trang Sổ làng."""
        page, state = data.BOOK[cmd["page"]], self.state
        done = state.book.get(page.id, 0)
        if done >= len(page.marks):
            raise RuleError("Trang này đã nhận hết quà.")
        if not self.stats.book_ready(page.id):
            raise RuleError(f"Cần đủ {page.marks[done]} {page.unit}.")
        thoc, gold = page.gifts[done]
        state.book[page.id] = done + 1
        state.thoc += thoc
        state.gold += gold
        title = page.title if done + 1 == len(page.marks) else ""
        if title:
            self.stats.award_title(title)
        words = " và ".join(word for word in (f"{data.fmt_money(thoc)} Thóc" * bool(thoc), f"{gold} Gold" * bool(gold)) if word)
        return Result(True, f"Nhận {words}!" + (f" Danh hiệu mới: {title}." if title else ""), {"thoc": thoc, "gold": gold, "title": title})

    def _title(self, cmd) -> Result:
        """Đeo một danh hiệu đang có: danh hiệu theo số Thóc hoặc danh hiệu được trao riêng."""
        title = cmd["title"]
        if title != self.state.wealth and title not in self.state.titles:
            raise RuleError("Bạn chưa có danh hiệu này.")
        self.state.title = title
        return Result(True, f"Từ nay bạn là {title}.")

    # ================================================== sạp cho thuê
    def _kiosk_rent(self, cmd) -> Result:
        kiosk = self._kiosk(cmd["kiosk"], need_rented=False)
        if kiosk.rented:
            raise RuleError("Sạp này bạn đang thuê rồi.")
        level, new = self.state.level, cmd["kiosk"]
        old = next((index for index, entry in enumerate(self.state.kiosks) if entry.rented), None)
        if old is not None:                               # mỗi người một sạp: hàng, tiền bán và giờ thuê còn lại dời sang sạp mới
            self._pay(thoc=self.kiosk_move_fee(new))
            moved, room = self.state.kiosks[old], data.KIOSK_SLOTS[new]
            for entry in moved.listings[room:]:
                self._add_item(entry.item, entry.qty)
            back, moved.listings = len(moved.listings[room:]), moved.listings[:room]
            self.state.kiosks[new], self.state.kiosks[old] = moved, Kiosk()
            return Result(True, "Đã chuyển sang sạp mới, sạp cũ đã trả lại." + (f" {back} món không đủ chỗ bày đã về túi." if back else ""), {"moved": old})
        self._pay(thoc=data.kiosk_rent(new, level))
        now = self.clock()
        kiosk.rented_until, kiosk.last_tick = now + data.KIOSK_RENT_SECONDS, now
        kiosk.till, kiosk.sold, kiosk.listings = 0, 0, []
        return Result(True, "Thuê sạp thành công! Hãy bày hàng lên bán.")

    def kiosk_move_fee(self, new: int) -> int:
        """Tiền phải thêm để dời từ sạp đang thuê sang sạp này: chỉ phần chênh, sang sạp rẻ hơn thì không mất gì."""
        old = next((index for index, entry in enumerate(self.state.kiosks) if entry.rented), new)
        return max(0, data.kiosk_rent(new, self.state.level) - data.kiosk_rent(old, self.state.level))

    def _one_kiosk(self, now: float) -> None:
        """File lưu từ hồi một người thuê được nhiều sạp: giữ sạp rộng nhất, các sạp kia trả hàng, tiền bán và tiền thuê của số giờ còn lại."""
        rented = [index for index, kiosk in enumerate(self.state.kiosks) if kiosk.rented]
        for index in rented[:-1]:
            kiosk = self.state.kiosks[index]
            for entry in kiosk.listings:
                self._add_item(entry.item, entry.qty)
            left = max(0.0, min(1.0, (kiosk.rented_until - now) / data.KIOSK_RENT_SECONDS))
            money = kiosk.till + round(data.kiosk_rent(index, self.state.level) * left)
            self.state.thoc += money
            self.state.kiosks[index] = Kiosk()
            self._emit("kiosk_closed", kiosk=index, money=money)
            self.dirty = True

    @staticmethod
    def _kiosk_price(price) -> int:
        """Giá người chơi đặt, tự do miễn là số nguyên dương trong khoảng cho phép."""
        if isinstance(price, bool) or not isinstance(price, int) or not 1 <= price <= data.KIOSK_PRICE_TOP:
            raise RuleError("Giá bán không hợp lệ.")
        return price

    def _kiosk_list(self, cmd) -> Result:
        kiosk = self._kiosk(cmd["kiosk"])
        item = self._item(cmd["item"])
        if not item.tradable:
            raise RuleError("Món này không bày bán được.")
        qty = self._need_int(cmd["qty"], 1, 999999)
        price = self._kiosk_price(cmd["price"])
        if len(kiosk.listings) >= data.KIOSK_SLOTS[cmd["kiosk"]]:
            raise RuleError("Sạp đã đầy, hãy gỡ bớt hàng.")
        self._take_item(item.id, qty)
        kiosk.listings.append(Listing(item.id, qty, price))
        if item.kind == "crop":
            self._progress("list", item.id, qty)
        return Result(True, f"Đã bày {qty} {item.name}.")

    def _kiosk_stock(self, cmd) -> Result:
        """Bày lại cả sạp theo `goods`: danh sách {item, qty, price}, mỗi món một lần. Món không có tên thì về túi."""
        kiosk, goods, stock = self._kiosk(cmd["kiosk"]), cmd["goods"], {}
        room = data.KIOSK_SLOTS[cmd["kiosk"]]
        if not isinstance(goods, list) or len(goods) > room:
            raise RuleError(f"Sạp chỉ bày được {room} món.")
        before: dict = {}
        for entry in kiosk.listings:
            before[entry.item] = before.get(entry.item, 0) + entry.qty
        for row in goods:
            item, price = self._item(row["item"]), self._kiosk_price(row["price"])
            if not item.tradable or item.id in stock:
                raise RuleError("Món này không bày bán được.")
            have = self.state.count(item.id) + before.get(item.id, 0)
            stock[item.id] = (min(self._need_int(row["qty"], 1, 999999), have), price)      # khách vừa mua bớt thì bày phần còn lại
        for entry in kiosk.listings:                      # kiểm tra xong hết mới động tới túi đồ
            self._add_item(entry.item, entry.qty)
        kiosk.listings = []
        for item_id, (qty, price) in stock.items():
            if qty:
                self._take_item(item_id, qty)
                kiosk.listings.append(Listing(item_id, qty, price))
                if data.ITEMS[item_id].kind == "crop" and qty > before.get(item_id, 0):
                    self._progress("list", item_id, qty - before.get(item_id, 0))
        return Result(True, "Đã định giá bán thành công. Chúc bạn may mắn." if kiosk.listings else "Đã cất hết hàng về túi.")

    def _kiosk_unlist(self, cmd) -> Result:
        kiosk = self._kiosk(cmd["kiosk"])
        slot = self._need_int(cmd["slot"], 0, max(data.KIOSK_SLOTS) - 1)
        if slot >= len(kiosk.listings):
            raise RuleError("Món này đã bán hết.")
        entry = kiosk.listings.pop(slot)
        self._add_item(entry.item, entry.qty)
        return Result(True, f"Đã gỡ {data.ITEMS[entry.item].name}.")

    def _kiosk_collect(self, cmd) -> Result:
        kiosk = self._kiosk(cmd["kiosk"])
        if not kiosk.till:
            raise RuleError("Chưa bán được gì để thu tiền.")
        money, kiosk.till = kiosk.till, 0
        self.state.thoc += money
        return Result(True, f"Thu {data.fmt_money(money)} Thóc từ sạp.")

    @staticmethod
    def buy_chance(item_id: str, price: int) -> float:
        """Xác suất một lượt khách trong làng mua: đặt đúng giá gốc 60%, gấp rưỡi 15%, gấp đôi 5%, quá KIOSK_FOLK_LIMIT lần thì không ai mua."""
        ratio = price / data.ITEMS[item_id].value
        return 0.0 if ratio > data.KIOSK_FOLK_LIMIT else min(0.95, 0.6 * ratio ** -3.5)

    def _run_kiosk(self, index: int, kiosk: Kiosk, now: float) -> None:
        if not kiosk.rented:
            return
        # Chặn trường hợp đồng hồ máy bị chỉnh lùi hoặc file lưu bị sửa.
        kiosk.last_tick = min(max(kiosk.last_tick, kiosk.rented_until - data.KIOSK_RENT_SECONDS), now)
        end = min(now, kiosk.rented_until)
        steps = int((end - kiosk.last_tick) // data.KIOSK_TICK_SECONDS)
        # Dữ liệu save hỏng cũng không thể tạo vòng lặp dài hơn một kỳ thuê.
        steps = min(steps, data.KIOSK_RENT_SECONDS // data.KIOSK_TICK_SECONDS)
        sold_qty = sold_money = paid = 0
        for _ in range(steps):
            kiosk.last_tick += data.KIOSK_TICK_SECONDS
            if not kiosk.listings:
                kiosk.last_tick = max(kiosk.last_tick, end - data.KIOSK_TICK_SECONDS)
                break
            entry = self.rng.choice(kiosk.listings)
            if self.rng.random() >= self.buy_chance(entry.item, entry.price):
                continue
            qty = min(entry.qty, self.rng.randint(1, 3))
            entry.qty -= qty
            sold_qty += qty
            sold_money += qty * entry.price
            paid += qty * data.kiosk_pay(entry.price)     # phần chênh là thuế khách trả thêm, không vào túi ai
            if entry.qty <= 0:
                kiosk.listings.remove(entry)
        if sold_qty:
            kiosk.sold += sold_qty
            kiosk.till += sold_money
            self.dirty = True
            self._emit("kiosk_sold", kiosk=index, qty=sold_qty, money=sold_money, tax=paid - sold_money)
        if now >= kiosk.rented_until:
            for entry in kiosk.listings:
                self._add_item(entry.item, entry.qty)
            self.state.thoc += kiosk.till
            self._emit("kiosk_expired", kiosk=index, money=kiosk.till)
            self.state.kiosks[index] = Kiosk()
            self.dirty = True

    # ================================================== đố vui
    def _quiz_start(self, cmd) -> Result:
        now, npc = self.clock(), cmd.get("npc", "to_su")
        timer = data.QUIZ_NPCS[npc]
        wait = min(getattr(self.state, timer) - now, data.QUIZ_COOLDOWN)
        if wait > 0:
            raise RuleError(f"{data.NPCS[npc].name} đang nghỉ, quay lại sau {data.fmt_time(wait)}.")
        fresh = [index for index in range(len(data.QUIZ)) if index not in self._asked]
        if len(fresh) < data.QUIZ_QUESTIONS:
            fresh, self._asked = list(range(len(data.QUIZ))), []
        picks = self.rng.sample(fresh, data.QUIZ_QUESTIONS)
        self._asked += picks
        self._quiz = {"picks": picks, "index": 0, "correct": 0, "thoc": 0, "exp": 0, "iq": 0, "npc": npc}
        setattr(self.state, timer, now + data.QUIZ_COOLDOWN)
        return Result(True, "", {"question": self._quiz_question(now)})

    def _quiz_question(self, start: float) -> dict:
        """Tạo câu hỏi gửi cho client; đáp án đúng chỉ giữ lại ở engine."""
        quiz = self._quiz
        text, answers, right = data.QUIZ[quiz["picks"][quiz["index"]]]
        order = list(range(len(answers)))
        self.rng.shuffle(order)
        quiz["right"] = order.index(right)
        quiz["deadline"] = start + data.QUIZ_SECONDS
        return {"number": quiz["index"] + 1, "total": data.QUIZ_QUESTIONS, "text": text,
                "answers": [answers[i] for i in order], "deadline": quiz["deadline"]}

    def _quiz_answer(self, cmd) -> Result:
        quiz = self._quiz
        if quiz is None:
            raise RuleError("Chưa bắt đầu đố vui.")
        now = self.clock()
        # Cho phép trễ 1 giây để bù độ trễ khung hình hoặc mạng.
        correct = cmd.get("choice") == quiz["right"] and now <= quiz["deadline"] + 1
        payload = {"correct": correct, "right": quiz["right"], "question": None}
        if correct:
            quiz["correct"] += 1
            if quiz["npc"] == "tu_mom":
                quiz["iq"] += data.QUIZ_REWARD_IQ
                self.stats.add_skill_progress("iq", 100 * data.QUIZ_REWARD_IQ)
            else:
                quiz["thoc"] += data.QUIZ_REWARD_THOC
                self.state.thoc += data.QUIZ_REWARD_THOC
                quiz["exp"] += self._gain_exp(data.QUIZ_REWARD_EXP)
            self._progress("quiz_correct", "")
        quiz["index"] += 1
        if quiz["index"] < data.QUIZ_QUESTIONS:
            payload["question"] = self._quiz_question(now + data.QUIZ_REVEAL)
        else:
            payload["summary"] = {"correct": quiz["correct"], "total": data.QUIZ_QUESTIONS,
                                  "thoc": quiz["thoc"], "exp": quiz["exp"], "iq": quiz["iq"]}
            self._quiz = None
        return Result(True, "Chính xác!" if correct else "Sai mất rồi!", payload)

    # ================================================== câu cá
    def _fish_cast(self, cmd) -> Result:
        """Quăng cần: chọn sẵn con cá, có biến dị không, có hụt không và giờ cắn câu, nhưng không nói cho client biết là cá gì."""
        if self.state.map_id != data.FISH_MAP:
            raise RuleError("Hãy ra Bến Thuyền để câu cá.")
        rod, bait = self.stats.rod, data.BAITS.get(cmd.get("bait", data.BAIT))
        if rod is None:
            raise RuleError("Bạn chưa có cần câu. Hãy chế tạo Cần câu tre ở Nhà HTX nhé!")
        if bait is None:
            raise RuleError("Món này không làm mồi câu được.")
        now, school = self.clock(), None
        if cmd.get("x") is not None:
            school = data.school_at(now, cmd["x"], cmd["y"])
        self._need_stamina(data.STAMINA_COST["fish"])
        self._take_item(bait.id, 1)
        self.stats.consume_stamina(data.STAMINA_COST["fish"])
        pool = [fish for fish in data.FISH.values() if self.state.level >= fish.level]
        rare = bait.rare * (1 if school is None else data.SCHOOL_RARE)
        fish = self.rng.choices(pool, [entry.weight * (rare if entry.level >= data.FISH_RARE else 1) for entry in pool])[0]
        mutant = fish.id in data.FISH_BOOK and self.rng.random() < rod.mutant * (1 if school is None else data.SCHOOL_MUTANT)
        slip = self.rng.random() < fish.miss * rod.miss * bait.miss
        self._line = {"fish": fish, "mutant": mutant, "slip": slip, "number": 1, "misses": 0}
        start = now + self.rng.uniform(*data.FISH_BITE) * (1 if school is None else data.SCHOOL_BITE) / (1 + self.stats.boon("meo"))
        if slip:                                          # cá chỉ rỉa mồi: phao động rồi thôi, không có lượt giật nào
            self._line["round"] = {"start": start, "slip": True}
            return Result(True, "", {"round": dict(self._line["round"]), "school": school is not None})
        return Result(True, "", {"round": self._fish_round(start), "school": school is not None})

    @staticmethod
    def _fish_pulls(line: dict) -> int:
        return line["fish"].pulls + (data.MUTANT_FISH[1] if line["mutant"] else 0)

    def _fish_round(self, start: float) -> dict:
        """Một lượt giật: vạch chạy từ lúc `start`, phải bấm khi vạch nằm trong vùng xanh."""
        line, fish = self._line, self._line["fish"]
        zone, period = (fish.zone * data.MUTANT_FISH[2], fish.period * data.MUTANT_FISH[3]) if line["mutant"] else (fish.zone, fish.period)
        line["round"] = {"start": start, "deadline": start + data.FISH_SECONDS, "period": round(period, 3),
                         "zone": round(self.rng.uniform(0.08, 0.92 - zone), 3), "width": round(zone, 3),
                         "number": line["number"], "total": self._fish_pulls(line),
                         "chances": data.FISH_MISSES - line["misses"]}
        return dict(line["round"])

    def _fish_pull(self, cmd) -> Result:
        line = self._line
        if line is None:
            raise RuleError("Bạn chưa quăng cần.")
        now, turn = self.clock(), line["round"]
        if now < turn["start"]:
            if line["number"] > 1 or line["misses"]:
                raise RuleError("Chờ cá quẫy xong đã.")
            self._line = None
            return Result(True, "Giật sớm quá, cá chạy mất!", {"outcome": "early", "hit": False})
        if line["slip"]:
            self._line = None
            return Result(True, "Hụt rồi, cá rỉa mất mồi!", {"outcome": "slip", "hit": False})
        spot = data.fish_marker(now - turn["start"], turn["period"])
        hit = (now <= turn["deadline"]
               and turn["zone"] - data.FISH_SLACK <= spot <= turn["zone"] + turn["width"] + data.FISH_SLACK)
        if hit:
            line["number"] += 1
            if line["number"] > self._fish_pulls(line):
                return self._land_fish(line["fish"], line["mutant"])
        else:
            line["misses"] += 1
            if line["misses"] > data.FISH_MISSES:
                self._line = None
                return Result(True, "Cá sổng mất rồi!", {"outcome": "lost", "hit": False})
        return Result(True, "Trúng rồi, kéo tiếp!" if hit else "Trượt rồi, còn một cơ hội!",
                      {"outcome": "fight", "hit": hit, "round": self._fish_round(now + data.FISH_PAUSE)})

    def _land_fish(self, fish, mutant: bool) -> Result:
        """Cá vào túi, thưởng Thóc và EXP ngay; cá biến dị được gấp mấy lần."""
        self._line = None
        key, times = (fish.id + data.MUTANT, data.MUTANT_FISH[0]) if mutant else (fish.id, 1)
        first = key in data.FISH_LOG and key not in self.state.fish_log
        self._add_item(key, 1)
        if key in data.FISH_LOG:
            self.state.fish_log[key] = self.state.fish_log.get(key, 0) + 1
            self._progress("fish", fish.id)
        grams, best = self._weigh(fish, mutant), self.state.fish_best.get(key, 0)
        record = 0 < best < grams                          # con đầu tiên chỉ ghi sổ, chưa tính là phá kỷ lục
        if grams > best:
            self.state.fish_best[key] = grams
        thoc, exp = fish.thoc * times * (1 + data.RECORD_THOC * record), self._gain_exp(fish.exp * times)
        self.state.thoc += thoc
        name = data.ITEMS[key].name + (f" {data.fmt_weight(grams)}" if grams else "")
        return Result(True, f"Câu được {name}" + (f", +{thoc} Thóc" if thoc else "") + f", +{exp} EXP",
                      {"outcome": "caught", "hit": True, "fish": key, "mutant": mutant, "thoc": thoc, "exp": exp, "first": first,
                       "grams": grams, "record": record})

    def _weigh(self, fish, mutant: bool) -> int:
        """Con cá nặng mấy gram: phần lớn là cá nhỏ, thỉnh thoảng mới có con to. Cá biến dị nặng gấp rưỡi."""
        if not fish.grams:
            return 0
        low, high = fish.grams
        return round((low + (high - low) * self.rng.random() ** 2.5) * (1.5 if mutant else 1))

    def _fish_stop(self, cmd) -> Result:
        self._line = None
        return Result(True)

    # ================================================== lợp và xuồng
    def _trap_set(self, cmd) -> Result:
        """Thả một cái lợp có mồi xuống sông, chỗ do client chọn (cạnh mũi xuồng)."""
        if self.state.map_id != data.FISH_MAP:
            raise RuleError("Hãy ra Bến Thuyền để thả lợp.")
        bait = data.BAITS.get(cmd.get("bait", data.BAIT))
        if bait is None:
            raise RuleError("Món này không làm mồi được.")
        (left, top, width, height), traps = data.RIVER, self.state.traps
        x, y, boat = round(cmd["x"]), round(cmd["y"]), data.BOATS[self.state.boat]
        if not (left <= x <= left + width and top <= y <= top + height):
            raise RuleError("Chỗ này không thả lợp được.")
        if len(traps) >= boat.traps:
            raise RuleError(f"{boat.name} chỉ lo được {boat.traps} cái lợp cùng lúc.")
        if any(math.hypot(trap["x"] - x, trap["y"] - y) < data.TRAP_GAP for trap in traps):
            raise RuleError("Gần đây đã có lợp rồi, chèo ra xa một chút nhé.")
        for need in (data.TRAP, bait.id):
            if not self.state.count(need):
                raise RuleError(f"Bạn chưa có {data.ITEMS[need].name}.")
        self._take_item(data.TRAP, 1)
        self._take_item(bait.id, 1)
        seconds = data.TRAP_SECONDS * bait.wait
        traps.append({"x": x, "y": y, "bait": bait.id, "ready_at": self.clock() + seconds})
        return Result(True, f"Đã thả lợp, {data.fmt_time(seconds)} nữa quay lại nhé.")

    def _trap_lift(self, cmd) -> Result:
        """Kéo lợp lên; chưa tới giờ thì chỉ lấy lại được cái lợp."""
        index = self._need_int(cmd["trap"], 0, len(self.state.traps) - 1)
        trap = self.state.traps[index]
        if self.state.map_id != data.FISH_MAP:
            raise RuleError("Hãy ra Bến Thuyền để kéo lợp.")
        del self.state.traps[index]
        self._add_item(data.TRAP, 1)
        if self.clock() < trap["ready_at"]:
            return Result(True, "Kéo lên sớm quá, lợp còn trống trơn.", {"items": {}, "exp": 0})
        found, exp = {}, 0
        for item, _weight, low, high, value in self.rng.choices(data.TRAP_LOOT, [row[1] for row in data.TRAP_LOOT],
                                                                k=data.BAITS[trap["bait"]].catch):
            found[item] = found.get(item, 0) + self.rng.randint(low, high)
            exp += value
        for item, amount in found.items():
            self._add_item(item, amount)
        exp = self._gain_exp(exp)
        words = ", ".join(f"{amount} {data.ITEMS[item].name}" for item, amount in found.items())
        return Result(True, f"Lợp được {words}, +{exp} EXP", {"items": found, "exp": exp})

    def _boat_buy(self, cmd) -> Result:
        order, boat = list(data.BOATS), data.BOATS[cmd["boat"]]
        if order.index(boat.id) <= order.index(self.state.boat):
            raise RuleError("Bạn đã có xuồng tốt bằng hoặc hơn chiếc này rồi.")
        self._pay(thoc=boat.thoc)
        self.state.boat = boat.id
        return Result(True, f"Bạn đã có {boat.name}!")

    # ================================================== đánh quái
    # Engine giữ máu, sát thương, thời gian hồi và phần thưởng; vị trí, né đòn do trận chung giữ (arena.py).
    # Engine đứng một mình, không có `world`, thì đánh kiểu cũ: ai gọi lệnh thì tự khai trúng hay không. Trò chơi không
    # dùng tới, chỉ để kiểm thử luật cho gọn.
    def _start_hunt(self, floor=0, hp=0, qi=data.QI_START, maze=0, secret="", body=None, night=False, verse=False, seed=0) -> dict:
        """`floor`: 1 trở lên là tầng Tàng Kinh Các, `maze`: tầng Mê Cung, đều 0 là khu trong data.GROUNDS đang đứng.
        `secret`: loại mê cung bí ẩn có lối vào ở tầng `maze`, dựng từ hạt giống `seed`. `hp`: 0 là đầy máu. `body`: tình trạng thú cưng mang từ chỗ vừa rời, xem `_carry_pet`."""
        place = "tower" if floor else "maze" if maze else data.MOUND_MAP if night else data.VERSE_MAP if verse else ""
        mode = self.state.modes[place] if place else data.MODE
        line = 0 if place else data.line_of(self.state.map_id, self.state.channel)
        if self.world and self.world.shared(self.state.map_id):
            return self.enter_room(self.world.room(self.state.map_id, mode, self.party, line, (secret, seed, maze) if secret else None), hp, qi, body)
        if line and line != self._herd_line:              # trận kiểu cũ: đổi kênh thì đổi bầy
            self._herd_line, self._herds["bamboo"] = line, [{"kind": kind, "hp": data.foe(kind, line=line).hp, "back": 0.0} for kind in data.LINES[line].herd]
        now, herd = self.clock(), [] if place else self._herds[self.state.map_id]
        self._open_hunt(now, hp, qi, body, floor=floor, maze=maze, mode=mode, line=line, foes=herd)
        if night:                                         # Gò Ma: bầy quái ra dần theo giờ của đêm
            self.events = [event for event in self.events if event["kind"] != "foe_back"]
            self._hunt["night"] = Night(mode, now, self.rng)
            self._hunt["foes"] = self._hunt["night"].foes
            return self._hunt_start()
        if verse:                                         # Phu Tử Trận: mỗi con chuột một chữ, boss đợi tới khi xếp xong câu thơ
            self.events = [event for event in self.events if event["kind"] != "foe_back"]
            self._hunt["verse"] = verse = Verse(mode, draw_line(mode, self.state.phutu_seen, self.rng), now, self.rng)
            self._hunt["foes"] = verse.foes
            return self._hunt_start()
        if floor:
            self.events = [event for event in self.events if event["kind"] != "foe_back"]
            spot = data.TOWER[floor - 1]                  # boss đợi ở ngoài với 0 máu cho tới khi hết quái nhỏ
            self._hunt["foes"] = [{"kind": kind, "hp": data.foe(kind, 0, mode).hp, "back": 0.0} for kind in spot.mobs]
            self._hunt["foes"].append({"kind": spot.boss, "hp": 0, "back": 0.0})
            return self._hunt_start()
        if secret:
            self._fill_secret(data.SECRETS[secret], maze)
            return self._hunt_start()
        if maze:                                          # tầng đã dọn hôm nay thì vắng quái, cổng mở sẵn
            self.events = [event for event in self.events if event["kind"] != "foe_back"]
            spot, done = data.MAZE[maze - 1], maze in self.state.maze_cleared
            self._hunt["foes"] = [{"kind": kind, "hp": 0 if done or kind == spot.boss else data.foe(kind, maze, mode).hp, "back": 0.0}
                                  for kind in (*spot.mobs, *([spot.boss] if spot.boss else []))]
            self._hunt["open"], self.state.maze_deep = done, max(self.state.maze_deep, maze)
            return self._hunt_start()
        self._settle(now)
        return self._hunt_start()

    def _open_hunt(self, beat: float, hp: int, qi: int, body: dict | None, **more) -> None:
        """Vào thế đánh nhau. `beat`: giờ của trận lúc này. `more`: khu nào, mức nào, bầy quái nào."""
        if body:                                          # giờ trong đó đang tính từ lúc rời trận cũ
            body = {**body, "hurt_at": body["hurt_at"] + beat, "safe": body["safe"] + beat, "down": body["down"] + beat if body["down"] else 0.0}
        self._hunt = {"hp": hp or data.max_hp(self.state.level), "safe": 0.0, "ready": 0.0, "count": 0, "shots": {},
                      "secret": None, "night": None, "verse": None, "open": False, "helped": False,
                      "qi": qi, "combo": (0, -1.0), "arts": {}, "burns": {},       # burns: quái -> lúc hết cháy
                      "pet_ready": 0.0, "pet_rest": 0.0,
                      # phần máu lúc trúng đòn gần nhất, lúc đó là lúc nào, còn né đòn tới lúc nào, gục tới lúc nào (0 là đang đứng).
                      # Mọi thú cưng dùng chung, nên đổi con khác giữa trận không được thêm mạng.
                      "body": body or {"part": 1.0, "hurt_at": beat, "safe": 0.0, "down": 0.0}, **more}
        self._fill_art_slots()

    def _settle(self, now: float) -> None:
        """Khu trong data.GROUNDS chưa có ai: quái bị thương thì lành lại, boss chưa tới giờ thì còn đi vắng."""
        ground = data.GROUNDS.get(self.state.map_id)
        for foe in self._hunt["foes"]:
            if foe["hp"] > 0:
                if ground.alone and "bless" not in foe:
                    foe["bless"] = data.draw_bless(self.rng)      # hang Chằn Tinh: lần đầu gặp
                foe["hp"] = self._kind(foe).hp
        back = self.state.boss_back(ground.map) if ground and ground.ready else 0.0
        if back > now:                                    # giờ boss quay lại được lưu cùng tiến trình chơi
            self._hunt["foes"][-1].update(hp=0, back=back)
        self._revive_foes(now)
        self.events = [event for event in self.events if event["kind"] != "foe_back"]

    def enter_room(self, room, hp=0, qi=data.QI_START, body=None) -> dict:
        """Vào một trận chung. Đủ cấp, đủ Thể lực chưa là việc của lệnh `travel`; bạn máy đi theo thì gọi thẳng vào đây."""
        self._open_hunt(room.time, hp, qi, body, floor=room.floor, maze=room.maze, mode=room.mode, line=room.line, foes=room.bodies)
        self._hunt["open"] = room.open
        if room.regrow and room.empty:                    # đã có người đánh dở ở đó thì quái đang sao để nguyên vậy
            self._settle(self.clock())
        self.seat = room.join(self)
        self.social.muster()
        return self._hunt_start() | {"seat": self.seat.id}

    def _onward(self, map_id: str, **how) -> dict:
        """Đi tiếp trong cùng một phó bản: rời trận cũ, vào trận mới, bạn máy theo cùng. `how`: xem `_start_hunt`."""
        seat = self.fight
        pals = [bot.name for bot in seat.room.bots if bot.leader is seat] if seat else []
        self.leave_fight()
        self.state.map_id, self._line = map_id, None
        start = self._start_hunt(**how)
        for name in pals:                                 # bạn máy gọi bằng lệnh thử cũng đi theo; dân làng trong tổ thì muster đã gọi
            if name not in self.party.pals:
                Buddy(self.seat, name)
        return start

    # ---- trận chung (arena.py)
    @property
    def fight(self):
        """Chỗ của mình trong trận chung đang đánh, None là đang đánh kiểu cũ hoặc không đánh gì."""
        return self.seat if self.seat and not self.seat.gone else None

    def _beat(self) -> float:
        """Đồng hồ của trận đang đánh. Trận chung có đồng hồ riêng, đứng lại khi mọi người trong trận đều mở cửa sổ."""
        return self.seat.room.time if self.seat and not self.seat.gone else self.clock()

    def by_room(self, what: str, cmd: dict) -> Result:
        """Trận chung ra lệnh thay cho máy người chơi: trúng đòn, thú cưng cắn, vết cháy."""
        self._inside = True
        try:
            result = self._commands[what](cmd)
        except RuleError as error:
            return Result(False, str(error))
        finally:
            self._inside = False
        self.stats.refresh_ranks()
        self.dirty = True
        return result

    def reward(self, foe: dict, luck: float = 1) -> dict:
        """Phần thưởng của riêng người này khi con quái cả nhóm cùng đánh vừa gục."""
        loot = self._defeat(foe, luck)
        self.stats.refresh_ranks()
        self.dirty = True
        return loot

    def _judged(self) -> None:
        """Ở trận chung, trúng đòn hay không là do bộ luật xét, máy người chơi không được tự khai."""
        if self.fight and not self._inside:
            raise RuleError("Trận này do bộ luật xét.")

    def _need_seat(self):
        if not self.fight:
            raise RuleError("Bạn không ở trong trận chung nào.")
        return self.fight

    def _step(self, cmd) -> Result:
        return Result(True, "", self._need_seat().step(cmd))

    def _pause(self, cmd) -> Result:
        self._need_seat().paused = cmd["on"] is True
        return Result(True)

    def _dodge(self, _cmd) -> Result:
        self._need_seat().dodge()
        return Result(True)

    def _finish(self, cmd) -> Result:
        self._need_seat().finish(cmd.get("weapon", ""))
        return Result(True)

    def leave_fight(self) -> None:
        if self.seat:
            self.seat.room.leave(self.seat)
            self.seat = None

    # ---- người đánh người
    @property
    def sheltered(self) -> bool:
        """Vừa thua xong nên chưa ai được đánh; đồng hồ máy chỉnh lùi cũng không kẹt."""
        return 0 < self._shelter_until - self.clock() <= data.PK_SHELTER

    def _pk(self, cmd) -> Result:
        """Bật hoặc tắt PK. Ở khu không có quái thì bật mới vào trận; `x`, `y` là chỗ đang đứng lúc đó."""
        state, seat = self.state, self.fight
        if cmd["on"] is not True:
            if seat and seat.heated:
                raise RuleError(f"Vừa đánh nhau xong, {math.ceil(seat.heat - seat.room.time)} giây nữa mới tắt PK được.")
            self.pk = False
            if state.map_id in data.PK_CALM:
                self.leave_fight()
                self._hunt = None
            return Result(True, "Đã tắt PK.")
        if state.map_id == data.ARENA_MAP:
            raise RuleError("Ở Đấu Trường thì ghi danh lên sàn, không cần bật PK.")
        if state.map_id == "market":
            raise RuleError("Chợ Làng là vùng an toàn, không PK được.")
        if state.map_id not in data.PK_MAPS or not self.world:
            raise RuleError("Khu này không PK được.")
        if state.level < data.PK_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.PK_LEVEL} mới PK được.")
        self.pk, self._shelter_until, start = True, 0.0, {}
        if not seat:
            start = {"hunt": self._start_hunt()}
            spot = cmd.get("x"), cmd.get("y")
            if all(isinstance(value, (int, float)) and math.isfinite(value) for value in spot) and not self.seat.room.field.blocked(*spot):
                self.seat.room.stand(self.seat, *map(float, spot))
        return Result(True, "Đã bật PK: đánh được người khác, và người khác cũng đánh được bạn!", start)

    def _need_rival_seat(self):
        """Đang bật PK ở khu PK được thì mới gọi đối thủ máy được."""
        if not self.pk or not self.fight:
            raise RuleError("Hãy ra khỏi Chợ Làng rồi bấm G để bật PK trước đã.")
        return self.fight

    # ---- Đấu Trường (bout.py)
    def _need_bout(self):
        """Lượt đấu ở Đấu Trường mình đang đứng."""
        if not self.fight or not self.fight.room.bout:
            raise RuleError("Hãy tới Đấu Trường trước đã.")
        return self.fight.room.bout

    def _bout(self, cmd) -> Result:
        """`on`: ghi danh lên sàn; tắt là rút tên, đang đánh thì là chịu thua."""
        bout, seat = self._need_bout(), self.fight
        if cmd["on"] is not True:
            fought = bout.fights(seat)
            bout.quit(seat)
            return Result(True, "Bạn đã bỏ cuộc, ra ngoài sàn nghỉ nhé." if fought else "Đã rút tên.")
        if self.state.level < data.PK_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.PK_LEVEL} mới lên sàn được. Cứ đứng xem đã nhé!")
        bout.sign(seat)
        return Result(True, "Đã ghi danh! " + ("Trận này xong là tới lượt bạn." if bout.phase not in ("idle", "call") else
                                               "Chờ thêm người nữa là vào trận." if len(bout.queue) < 2 else "Sắp vào trận, thủ thế đi!"))

    def _bout_bots(self, cmd) -> Result:
        """Mời `count` đối thủ máy ghi danh ở mức `mode`. Chỉ mời được lúc sàn đang trống, đánh xong một lượt thì họ về."""
        bout, seat, count = self._need_bout(), self.fight, self._need_int(cmd["count"], 1, data.BOUT_MAX)
        if cmd["mode"] not in data.MODES:
            raise RuleError("Không có mức độ này.")
        if bout.phase not in ("idle", "call"):
            raise RuleError("Trên sàn đang có trận, chờ xong đã nhé.")
        if seat.room.bots:
            raise RuleError("Đã có đối thủ máy ghi danh rồi.")
        if len(bout.queue) + count > data.BOUT_MAX:
            raise RuleError(f"Mỗi lượt chỉ {data.BOUT_MAX} người lên sàn thôi.")
        for _ in range(count):
            bout.sign(Gladiator(seat, cmd["mode"]).player)
        return Result(True, f"{count} đối thủ máy (mức {data.MODES[cmd['mode']].name}) đã ghi danh.")

    def _cheer(self, cmd) -> Result:
        """Khán giả thả một mặt cảm xúc cho cả Đấu Trường cùng thấy."""
        bout, seat = self._need_bout(), self.fight
        if cmd["mood"] not in data.CHEERS:
            raise RuleError("Không có mặt cảm xúc này.")
        if bout.fights(seat):
            raise RuleError("Đang trên sàn, lo đánh đã!")
        if 0 <= seat.room.time - self._cheer_at < data.CHEER_REST:
            raise RuleError("Từ từ, hụt hơi bây giờ.")
        self._cheer_at = seat.room.time
        seat.room.tell({"kind": "cheer", "who": seat.id, "mood": cmd["mood"]})
        return Result(True)

    def refresh(self) -> None:
        """Vừa được đưa lên sàn hoặc về khán đài: máu, Nội lực, chiêu và thú cưng trở lại như mới vào trận."""
        self._hunt.update(hp=data.max_hp(self.state.level), qi=data.QI_START, safe=0.0, ready=0.0, shots={}, combo=(0, -1.0), arts={}, pet_ready=0.0, pet_rest=0.0)
        self._hunt["body"].update(part=1.0, hurt_at=self._beat(), safe=0.0, down=0.0)

    def wounded(self, damage: int, name: str, bout: bool = False) -> dict:
        """Vừa trúng đòn của người chơi `name`. Hết máu thì về Chợ Làng, không mất gì, và được che một lúc.

        `bout`: đang trên sàn Đấu Trường, hết máu chỉ là bị loại, chỗ đứng và máu do bout.py lo.
        """
        hunt = self._hunt
        hunt["hp"] = max(0, hunt["hp"] - damage)
        self._gain_qi("pk_hurt")
        fallen = hunt["hp"] == 0
        if bout:
            return {"damage": damage, "hp": hunt["hp"], "qi": hunt["qi"], "fallen": fallen, "out": True,
                    "message": f"{name} đã hạ bạn! Ra ngoài sàn nghỉ, xem tiếp nhé." if fallen else ""}
        if fallen:
            self._hunt, self.state.map_id, self.pk, self._shelter_until = None, "market", False, self.clock() + data.PK_SHELTER
            self.dirty = True
        return {"damage": damage, "hp": hunt["hp"], "qi": hunt["qi"], "fallen": fallen,
                "message": f"{name} đã hạ bạn! Bà con dìu về Chợ Làng nghỉ, bạn không mất gì." if fallen else ""}

    def pet_wounded(self, part: float) -> dict:
        """Thú cưng dính đòn của người chơi khác, mất `part` phần máu."""
        body, now, top = self._hunt["body"], self._beat(), self.stats.get_pet_hp(self.stats.pet.id)
        before = self._pet_part()
        left = max(0.0, before - part)
        body.update(part=left, hurt_at=now, safe=now + data.PET_SAFE, down=0.0 if left else now + data.PK_PET_DOWN, sleep=data.PK_PET_DOWN)
        return {"damage": max(1, round((before - left) * top)), "part": left, "down": 0.0 if left else data.PK_PET_DOWN}

    def tire_pet(self) -> None:
        """Thú cưng vừa cắn một người."""
        pet = self.stats.pet
        self._pet_tire(pet.id, data.PET_FULL * pet.cooldown / (pet.belly * 60))

    def _hunt_start(self) -> dict:
        """Những gì client cần để dựng trận đánh."""
        foes, body = self._hunt["foes"], self._hunt["body"]
        start = {"pet": {"part": self._pet_part(), "down": max(0.0, body["down"] - self._beat())},
                 "hp": self._hunt["hp"], "qi": self._hunt["qi"], "floor": self._hunt["floor"], "maze": self._hunt["maze"], "mode": self._hunt["mode"], "line": self._hunt["line"], "meal": self._meal_wait(),
                 "foes": [foe["hp"] for foe in foes], "kinds": [foe["kind"] for foe in foes], "bless": [foe.get("bless", "") for foe in foes]}
        if night := self._hunt["night"]:
            start["night"] = night.status() | {"best": self.state.goma_best.get(night.mode, 0)}
        if verse := self._hunt["verse"]:
            start["verse"] = verse.status(self._beat()) | {"begun": verse.begun}
        if secret := self._hunt["secret"]:                # rương nào là bẫy thì không gửi
            return start | {"secret": {"kind": secret["kind"], "until": secret["pool"]["until"], "locked": secret["pool"]["locked"]}}
        if floor := self._hunt["maze"]:                   # chỉ gửi những gì người chơi được biết: cổng đã thử, cổng có đom đóm
            right, hint = self._guide._maze_plan(floor)
            start |= {"open": self._hunt["open"], "hint": hint, "tried": self._guide._maze_marks(floor, right)}
            if plan := self._secret_here(floor):
                start["nook"] = plan[2]                   # tầng này có lối ẩn, giao diện đổi số này ra chỗ giấu
        return start

    def _kind(self, foe: dict) -> data.Foe:
        hunt = self._hunt
        base = data.mound_foe(foe["kind"], foe["rank"], hunt["mode"]) if hunt["night"] else data.foe(foe["kind"], hunt["maze"], hunt["mode"], hunt["line"])
        return data.blessed(base, foe.get("bless", ""))

    def _rouse(self, index: int, foe: dict, arm: bool) -> None:
        """Con quái này ra sân với đầy máu. `arm`: nếu là boss thì bốc bùa mới."""
        if arm and self._kind(foe).boss:
            foe["bless"] = data.draw_bless(self.rng)
        foe["hp"] = self._kind(foe).hp
        self._emit("foe_back", foe=index, hp=foe["hp"], bless=foe.get("bless", ""))

    def _revive_foes(self, now: float) -> None:
        ground = data.GROUNDS.get(self.state.map_id)
        for index, foe in enumerate(self._hunt["foes"]):
            if foe["hp"] <= 0 and not 0 < foe["back"] - now <= self._kind(foe).respawn:    # đồng hồ chỉnh lùi cũng không kẹt
                self._rouse(index, foe, bool(ground and ground.alone))

    def _need_hunt(self) -> dict:
        if self._hunt is None:
            raise RuleError("Hãy tới nơi có quái trước đã.")
        return self._hunt

    def _foe(self, index) -> dict:
        foes = self._need_hunt()["foes"]
        foe = foes[self._need_int(index, 0, len(foes) - 1)]
        if foe["hp"] <= 0:
            raise RuleError("Con này đã bị hạ.")
        return foe

    def _new_shot(self, weapon: str, blows: tuple, targets: int, **more) -> int:
        """Phát một mã đòn. `blows`: hệ số sức đánh của nhát thứ nhất, thứ hai... trên cùng một con quái."""
        hunt, now = self._hunt, self._beat()
        hunt["count"] += 1
        hunt["shots"] = {key: shot for key, shot in hunt["shots"].items() if shot["until"] >= now}
        hunt["shots"][hunt["count"]] = {"weapon": weapon, "until": now + data.HUNT_SHOT, "blows": blows, "targets": targets,
                                        "used": {}, "kind": "hit", **more}
        return hunt["count"]

    def _gain_qi(self, reason: str) -> None:
        self._hunt["qi"] = min(data.QI_MAX, self._hunt["qi"] + data.QI_GAIN[reason])

    def _arm(self, weapon) -> str:
        """Vũ khí của lần đánh này phải là món đang cầm; client gửi món khác lên là không được."""
        if weapon is not None and weapon != self.stats.arm:
            raise RuleError("Bạn không cầm vũ khí này.")
        return self.stats.arm

    def _attack(self, cmd) -> Result:
        """Ra đòn: kiểm tra hồi chiêu và phát một mã cú đánh, dùng được đúng một lần khi đòn tới nơi.

        `weapon`: bỏ trống là món đang cầm. `gap`: khoảng cách tới con quái đang ngắm, chỉ dùng cho cung.
        Ở trận chung thì `foe` là số thứ tự con đang ngắm, khoảng cách do bộ luật tự đo.
        """
        hunt, now, seat, aimed, gap = self._need_hunt(), self._beat(), self.fight, None, cmd.get("gap")
        weapon = self._arm(cmd.get("weapon"))
        kind, combo, power, slow = data.WEAPONS[weapon], 0, 1.0, 1.0
        if seat:
            seat.ready()
            if cmd.get("foe") is not None:
                aimed = seat.room.mark(self._mark(cmd["foe"]))
                if aimed.index >= data.RIVAL:
                    if why := seat.room.refuse(seat, aimed):
                        raise RuleError(why)
                else:
                    self._foe(aimed.index)
            gap = aimed.gap(seat.x, seat.y) if aimed else kind.reach / 2
        if kind.style == "arrow":
            slow, power = data.draw_factors(gap, kind.reach)
        elif kind.style == "blade":
            step, when = hunt["combo"]
            combo = (step + 1) % len(data.COMBO) if 0 <= now - when <= data.COMBO_SECONDS else 0
            power, slow = data.COMBO[combo]
        cooldown, night = self.stats.get_attack_cooldown(weapon) * slow, hunt["night"]
        if night:
            cooldown *= 1 - night.worth("phong") / 100
        wait = min(hunt["ready"] - now, cooldown)
        if wait > 0.05:                                   # nới một khung hình cho nhịp đánh đều tay
            raise RuleError("Chưa kịp lấy đà.")
        hunt["ready"] = now + cooldown
        if kind.style == "blade":
            hunt["combo"] = combo, now
        if night and seat and night.offer:                # đang được che để chọn bùa thì chưa đánh được
            raise RuleError("Chọn bùa đã.")
        extra = [self._new_shot(weapon, (data.SONG_TIEN,), 1, kind="burn") for _ in range(night.worth("song_tien"))] if night else []
        if extra and seat:                                # trận chung tự cho tên bùa bay
            seat.room.rule.volley(seat, extra, weapon, aimed)
            extra = []
        more = seat.shot(weapon, combo=combo, foe=aimed) if seat else {}
        return Result(True, "", {"shot": self._new_shot(weapon, (power,), kind.targets, **more), "weapon": weapon, "combo": combo, "wait": cooldown, "extra": extra})

    def _mark(self, index) -> int:
        """Số của một con quái, hoặc của một người chơi (từ data.RIVAL trở lên)."""
        if self.fight and not isinstance(index, bool) and isinstance(index, int) and index >= data.RIVAL:
            return index
        return self._need_int(index, 0, len(self._hunt["foes"]) - 1)

    def _strike(self, cmd) -> Result:
        """Đòn đã tới nơi: `targets` là các quái trúng đòn, sát thương do engine tính.

        Đòn thường và nhịp cháy chỉ báo một lần; võ công được báo nhiều lần, mỗi con trúng tối đa bằng số nhát của chiêu.
        """
        hunt, targets = self._need_hunt(), cmd["targets"]
        shot = hunt["shots"].get(cmd["shot"])
        if shot is None or shot["until"] < self._beat():
            raise RuleError("Cú đánh này đã hết hiệu lực.")
        seat = self.fight
        if seat and shot["kind"] == "burn":
            self._judged()                                # vết cháy do trận chung tự tính giờ
        weapon, art, used = data.WEAPONS[shot["weapon"]], shot["kind"] == "art", shot["used"]
        if not isinstance(targets, list) or not 1 <= len(targets) <= shot["targets"] or len(set(targets)) != len(targets):
            raise RuleError("Mục tiêu không hợp lệ.")
        foes, rivals = hunt["foes"], []
        if seat and shot["kind"] != "burn":
            targets = seat.check(shot, [self._mark(index) for index in targets])
            rivals = [index for index in targets if index >= data.RIVAL and used.get(index, 0) < len(shot["blows"])
                      and self._beat() - shot.get(index, -9) > data.PK_BLOW]      # máy gian không gửi dồn cả chiêu vào một lúc được
            targets = [index for index in targets if index < data.RIVAL]
        if art:                                           # chiêu diện rộng: con đã chết hoặc đã đủ nhát thì bỏ qua
            targets = [index for index in targets if foes[self._need_int(index, 0, len(foes) - 1)]["hp"] > 0
                       and used.get(index, 0) < len(shot["blows"])]
            if len({*used, *targets, *rivals}) > shot["targets"]:
                raise RuleError("Mục tiêu không hợp lệ.")
        found = [(index, self._foe(index)) for index in targets]
        if not art:
            del hunt["shots"][cmd["shot"]]
        verse, slip = hunt["verse"], False
        if verse:
            around = seat.around(shot) if seat else [self._need_int(index, 0, len(foes) - 1) for index in cmd.get("around", [])]
            right, slip = verse.aim(targets, around)
            slip = slip and shot["kind"] != "burn"        # vết cháy còn sót lại thì không tính là đánh sai
            if slip:
                verse.slip(self._beat())
            found = [(index, foe) for index, foe in found if index in right]
        power = self.stats.get_art_power(shot["art"], weapon.id) if art else self.stats.get_total_attack(weapon.id)
        mastery = data.WEAPON_SKILL.get(weapon.id)
        if mastery and found and shot["kind"] == "hit":
            self.stats.practice(mastery, data.PRACTICE["hit"])
        if found and shot["kind"] == "hit":
            self._gain_qi("hit")
        hits = []
        for index, foe in found:
            if foe["hp"] <= 0:                            # vừa tan theo boss trong chính đòn này
                continue
            count = used.get(index, 0)
            used[index] = count + 1
            hit = self._wound(index, foe, power * shot["blows"][count], 0 if shot["kind"] == "burn" else data.HUNT_CRIT[0] + self.stats.boon("khi"))
            if foe["hp"] and shot["kind"] != "burn" and not hit.get("miss"):
                self._afflict(weapon, index, hit)
            hits.append(hit)
        if seat:
            seat.room.landed(seat, shot, hits)
            clashes = []
            for index in rivals:
                count = used.get(index, 0)
                used[index], shot[index] = count + 1, self._beat()
                clashes.append(seat.room.clash(seat, seat.room.mark(index), shot, count))
            if not hits and shot["kind"] == "hit" and any(not hit.get("miss") for hit in clashes):
                self._gain_qi("pk_hit")
            seat.room.show(seat, clashes, seat.x, seat.y, 0, seat, weapon=weapon.id)
            hits = hits + clashes
        return Result(True, "", {"hits": hits, "qi": hunt["qi"], **({"slip": slip, **self._verse_news()} if verse else {})})

    def _wound(self, index: int, foe: dict, power: float, crit_odds: float, luck: float = 1) -> dict:
        """Trừ máu một con quái, hết máu thì trao thưởng (`luck` nhân tỉ lệ rơi đồ). Trả về những gì client cần để diễn."""
        hunt, bless = self._hunt, foe.get("bless", "")
        if bless and foe["hp"] and self.rng.random() < data.BLESS[bless].dodge:
            return {"foe": index, "damage": 0, "crit": False, "hp": foe["hp"], "miss": True}
        crit, night = crit_odds > 0 and self.rng.random() < crit_odds, hunt["night"]
        power *= 1 + self.stats.boon("ho")
        if night:
            power *= 1 + night.worth("luc") / 100
        damage = max(1, round(power * self.rng.uniform(0.85, 1.15) * (data.HUNT_CRIT[1] if crit else 1)))
        if night and night.worth("hut_mau"):
            self._mound_heal(min(damage, foe["hp"]) * night.worth("hut_mau") / 100, steal=True)
        before, foe["hp"], seat = foe["hp"], max(0, foe["hp"] - damage), self.fight
        hit = {"foe": index, "damage": damage, "crit": crit, "hp": foe["hp"]}
        if seat:
            seat.room.owe(seat, index, before - foe["hp"])
        if not foe["hp"]:
            self._gain_qi("kill")
            loot = seat.room.fell(seat, index, luck) if seat else self._defeat(foe, luck)
            if loot:                                      # góp quá ít sức thì không có phần
                hit["loot"] = loot
        elif hunt["floor"] and foe is hunt["foes"][-1] and foe["hp"] * 2 <= self._kind(foe).hp:
            self._call_helpers()
        return hit

    # ---- thú cưng đánh phụ
    def _pet_strike(self, cmd) -> Result:
        """Thú cưng đang dắt theo vừa cắn trúng `targets`. Nó tự có nhịp hồi riêng, không đụng tới nhịp đánh của chủ."""
        self._judged()
        hunt, now, pet, targets = self._need_hunt(), self._beat(), self._ready_pet(), cmd["targets"]
        if not isinstance(targets, list) or not 1 <= len(targets) <= pet.targets or len(set(targets)) != len(targets):
            raise RuleError("Mục tiêu không hợp lệ.")
        found = self._sure([(index, self._foe(index)) for index in targets])
        if min(hunt["pet_ready"] - now, pet.cooldown) > 0.05:
            raise RuleError("Thú cưng chưa kịp lấy đà.")
        hunt["pet_ready"] = now + pet.cooldown
        power = self.stats.get_pet_power(pet.id)
        hits = [self._wound(index, foe, power, pet.crit) for index, foe in found if foe["hp"] > 0]     # có con vừa tan theo boss
        self._pet_tire(pet.id, data.PET_FULL * pet.cooldown / (pet.belly * 60))
        return Result(True, "", {"hits": hits, "qi": hunt["qi"], **self._verse_news()})

    def _sure(self, found: list) -> list:
        """Phu Tử Trận: thú cưng chỉ làm đau được con mang đúng chữ, và không bao giờ làm chủ bị tính là đánh sai."""
        verse = self._hunt["verse"]
        right = verse.aim([index for index, _foe in found])[0] if verse else ()
        return [(index, foe) for index, foe in found if index in right] if verse else found

    def _ready_pet(self) -> data.Pet:
        pet = self.stats.pet
        if pet is None:
            raise RuleError("Bạn không dắt theo thú cưng.")
        if self._hunt and self._hunt["body"]["down"]:
            raise RuleError("Thú cưng đang gục, chờ nó tỉnh lại đã.")
        if self.state.pet_fed(pet.id) <= 0:
            raise RuleError(f"{self.state.pet_name(pet.id)} đói lả rồi. Bấm P để cho ăn nhé!")
        return pet

    # ---- máu thú cưng
    def _pet_part(self) -> float:
        body = self._hunt["body"]
        return 0.0 if body["down"] else data.pet_mend(body["part"], body["hurt_at"], self._beat())

    def _carry_pet(self, heal=0.0) -> dict:
        """Tình trạng thú cưng mang sang tầng khác, hồi thêm phần `heal`. Đang gục thì vẫn phải chờ cho đủ giờ. Mọi mốc giờ tính từ lúc này."""
        body, now = self._hunt["body"], self._beat()
        if not body["down"] and heal:
            body.update(part=min(1.0, self._pet_part() + heal), hurt_at=now)
        return {**body, "hurt_at": body["hurt_at"] - now, "safe": body["safe"] - now, "down": max(0.01, body["down"] - now) if body["down"] else 0.0}      # mỗi trận một đồng hồ

    def _wake_pet(self, now: float) -> None:
        """Thú cưng bị gục đứng dậy khi đã đủ giờ; đồng hồ chỉnh lùi cũng không kẹt."""
        body, (seconds, part) = self._hunt["body"], data.PET_REVIVE
        seconds = body.get("sleep", seconds)              # bị người khác đánh gục thì nằm lâu hơn
        if body["down"] and not 0 < body["down"] - now <= seconds:
            body.update(part=part, hurt_at=now, safe=0.0, down=0.0)
            self._emit("pet_back", part=part)

    def _pet_hurt(self, cmd) -> Result:
        """Thú cưng trúng đòn `move` của một con quái. Phòng thủ của chủ che cho nó luôn. Gục thì không mất gì, chỉ phải chờ."""
        self._judged()
        hunt, now, pet = self._need_hunt(), self._beat(), self.stats.pet
        body, (_kind, damage) = hunt["body"], self._blow(cmd)
        if pet is None or body["down"]:
            raise RuleError("Không có thú cưng nào để đánh.")
        if 0 < body["safe"] - now <= data.PET_SAFE + 0.01:
            raise RuleError("Vừa trúng đòn xong.")
        top, damage = self.stats.get_pet_hp(pet.id), self._soak(damage)
        left = max(0, round(self._pet_part() * top) - damage)
        body.update(part=left / top, hurt_at=now, safe=now + data.PET_SAFE, sleep=data.PET_REVIVE[0], down=0.0 if left else now + data.PET_REVIVE[0])
        return Result(True, "", {"damage": damage, "part": body["part"], "down": 0.0 if left else data.PET_REVIVE[0]})

    def _pet_entry(self, pet_id: str) -> dict:
        return self.state.pets.setdefault(pet_id, {"lv": 1, "exp": 0, "fed": data.PET_FULL})

    def _pet_tire(self, pet_id: str, amount: float) -> None:
        """Đánh thì đói dần; nhắc một lần khi sắp đói và một lần khi đói lả."""
        entry = self._pet_entry(pet_id)
        before, entry["fed"] = self.state.pet_fed(pet_id), round(max(0.0, self.state.pet_fed(pet_id) - amount), 3)
        if any(entry["fed"] <= mark < before for mark in (0, data.PET_PECKISH)):
            self._emit("pet_hungry", pet=pet_id, empty=entry["fed"] <= 0)

    def _pet_skill(self, cmd) -> Result:
        """Chiêu riêng của thú cưng (phím R). `targets` do client chọn theo chỗ đứng; con vừa chết thì bỏ qua. Ở trận chung thì bộ luật tự chọn và tự chạy động tác."""
        if self.fight and not self._inside:
            return Result(True, "", {"wait": self.fight.pet.call()})
        hunt, now, pet, targets = self._need_hunt(), self._beat(), self._ready_pet(), cmd["targets"]
        skill, foes = data.PET_SKILLS[pet.id], hunt["foes"]
        if min(hunt["pet_rest"] - now, skill.rest) > 0.05:
            raise RuleError(f"{skill.name} chưa hồi chiêu.")
        if not isinstance(targets, list) or len(targets) > skill.targets or len(set(targets)) != len(targets):
            raise RuleError("Mục tiêu không hợp lệ.")
        found = [(index, foes[index]) for index in targets if foes[self._need_int(index, 0, len(foes) - 1)]["hp"] > 0]
        lure = skill.targets > 0 and not skill.power
        if lure and any(self._kind(foe).boss for _index, foe in found):
            raise RuleError("Boss không mắc lừa đâu.")
        if skill.targets and not found or lure and hunt["verse"] and not hunt["verse"].furious(now):
            raise RuleError("Không có quái nào ở gần.")
        hunt["pet_rest"], hits = now + skill.rest, []
        payload = {"wait": skill.rest, "hits": hits, "lure": [index for index, _foe in found] if lure else [],
                   "hold": data.PET_LURE * self.stats.get_pet_boost(pet.id)}
        if not skill.targets:
            payload["gain"] = min(data.QI_MAX - hunt["qi"], self.stats.get_pet_crow(pet.id))
            hunt["qi"] += payload["gain"]
        elif skill.power:
            power = self.stats.get_pet_power(pet.id) * skill.power * self.stats.get_pet_boost(pet.id)
            for index, foe in self._sure(found):
                if foe["hp"] > 0:                         # có con vừa tan theo boss
                    hits.append(self._wound(index, foe, power, skill.crit, skill.luck))
        self._pet_tire(pet.id, data.PET_SKILL_MEAL)
        return Result(True, "", {**payload, "qi": hunt["qi"], **self._verse_news()})

    def _own_pet(self, pet: str) -> str:
        if pet not in data.PETS or pet not in self.state.wardrobe and pet != self.state.equipped["pet"]:
            raise RuleError("Bạn chưa có thú cưng này.")
        return pet

    def _pet_evolve(self, cmd) -> Result:
        """Tiến hóa một thú cưng đang có lên dạng kế tiếp. Cấp, EXP, độ no giữ nguyên."""
        pet, state = self._own_pet(cmd["pet"]), self.state
        form, old = state.pet_form(pet), state.pet_name(pet)
        if form >= len(data.PET_FORMS[pet]):
            raise RuleError(f"{old} đã tiến hóa tới dạng cao nhất.")
        level, thoc, needs = data.PET_EVOLVE[form]
        if state.pet_level(pet) < level:
            raise RuleError(f"{old} phải đạt cấp {level} mới tiến hóa được.")
        for key, amount in needs.items():
            if state.count(key) < amount:
                raise RuleError(f"Không đủ {data.ITEMS[key].name}.")
        self._pay(thoc=thoc)
        for key, amount in needs.items():
            self._take_item(key, amount)
        self._pet_entry(pet)["form"] = form + 1
        return Result(True, f"{old} đã tiến hóa thành {state.pet_name(pet)}!")

    def _pet_feed(self, cmd) -> Result:
        """Cho một thú cưng đang có ăn `qty` món; đủ no thì thôi, không ăn phí."""
        pet, item = self._own_pet(cmd["pet"]), self._item(cmd["item"])
        qty, name = self._need_int(cmd.get("qty", 1), 1, 999), self.state.pet_name(pet)
        if item.id not in data.pet_foods(pet):
            raise RuleError(f"{name} không ăn {item.name}.")
        fed, meal = self.state.pet_fed(pet), data.pet_meal(item.id)
        if fed > data.PET_FULL - 1:
            raise RuleError(f"{name} đang no căng, để dành nhé.")
        qty = min(qty, math.ceil((data.PET_FULL - fed) / meal))
        self._take_item(item.id, qty)
        entry = self._pet_entry(pet)
        entry["fed"] = min(data.PET_FULL, fed + meal * qty)
        return Result(True, f"{name} ăn {qty} {item.name}, độ no {int(entry['fed'])}/{data.PET_FULL}.")

    def _pet_exp(self, amount: int) -> None:
        """Thú cưng nhận EXP của quái vừa hạ; đuổi kịp cấp của chủ thì chờ ở vạch đầy."""
        pet, state = self.stats.pet, self.state
        if pet is None or self._hunt and self._hunt["body"]["down"]:       # đang gục thì không được phần
            return
        entry = self._pet_entry(pet.id)
        before, entry["exp"] = entry["lv"], entry["exp"] + amount
        while entry["lv"] < state.level and entry["exp"] >= data.pet_exp_to_next(entry["lv"]):
            entry["exp"] -= data.pet_exp_to_next(entry["lv"])
            entry["lv"] += 1
        entry["exp"] = min(entry["exp"], data.pet_exp_to_next(entry["lv"]))
        if entry["lv"] > before:
            self._emit("pet_up", pet=pet.id, level=entry["lv"])

    def _afflict(self, weapon, index: int, hit: dict) -> None:
        """Hiệu ứng của vũ khí: cháy (client báo từng nhịp bằng strike) hoặc chậm lại."""
        now, burns = self._beat(), self._hunt["burns"]
        if weapon.effect == "burn" and not 0 < burns.get(index, 0) - now <= data.BURN[0] * data.BURN[1]:
            count, every, part = data.BURN
            burns[index] = now + count * every
            hit["burn"] = [self._new_shot(weapon.id, (part,), 1, kind="burn") for _ in range(count)]
        elif weapon.effect == "chill":
            hit["chill"] = data.CHILL[0]

    # ---- võ công
    def _fill_art_slots(self) -> list:
        """Chiêu vừa mở mà còn phím trống thì tự đặt vào. Trả về các chiêu vừa đặt."""
        slots, placed = self.state.art_slots, []
        for key in data.ARTS:
            if "" in slots and key not in slots and self.stats.art_rank(key):
                slots[slots.index("")] = key
                placed.append(key)
        return placed

    def _known_art(self, art_id) -> data.Art:
        art = data.ARTS.get(art_id) if isinstance(art_id, str) else None
        if art is None:
            raise RuleError("Không có võ công này.")
        if not self.stats.art_rank(art_id):
            raise RuleError(f"Chưa mở {art.name}. {data.art_need(art)} đã nhé!")
        return art

    def _cast(self, cmd) -> Result:
        """Tung võ công: trừ Nội lực, trả về mã đòn để client báo từng con trúng chiêu."""
        hunt, now, seat = self._need_hunt(), self._beat(), self.fight
        art = self._known_art(cmd["art"])
        if seat:
            seat.ready()
        if hunt["arts"].get(art.id, 0) - now > 0.05:
            raise RuleError(f"{art.name} chưa hồi chiêu.")
        if hunt["qi"] < art.qi:
            raise RuleError(f"Chưa đủ Nội lực (cần {art.qi}). Đánh trúng quái để tích thêm!")
        weapon = self.stats.art_arm(art.id)
        if weapon is None:
            raise RuleError(f"Phải cầm {data.ITEMS[self.stats.art_weapon(art.id)].name} mới tung được {art.name}.")
        hunt["qi"] -= art.qi
        hunt["arts"][art.id] = now + art.rest
        if seat:
            seat.cast(art.id, cmd.get("foe"))
        more = seat.shot(weapon, art.id) if seat and art.blows else {}
        shot = self._new_shot(weapon, art.blows, art.targets, kind="art", art=art.id, **more) if art.blows else 0
        return Result(True, "", {"shot": shot, "weapon": weapon, "art": art.id, "qi": hunt["qi"], "wait": art.rest})

    def _learn(self, cmd) -> Result:
        """Luyện một chiêu đã mở lên bậc kế tiếp bằng trang bí kíp, ở Bờ Sông Luyện Võ."""
        art = self._known_art(cmd["art"])
        rank = self.stats.art_rank(art.id)
        if self.state.map_id != "dojo":
            raise RuleError("Hãy tới Bờ Sông Luyện Võ để luyện võ công.")
        if rank >= data.ART_MAX:
            raise RuleError(f"{art.name} đã luyện tới bậc cao nhất.")
        self._take_item("bi_kip", data.ART_PAGES[rank - 1])
        self.state.arts[art.id] = rank + 1
        return Result(True, f"{art.name} đã lên bậc {rank + 1}!")

    def _art_slot(self, cmd) -> Result:
        """Đặt một chiêu vào phím 2, 3, 4 (slot 0, 1, 2). Chiêu đang ở phím khác thì hai phím đổi chỗ."""
        slot, art, slots = self._need_int(cmd["slot"], 0, data.ART_SLOTS - 1), self._known_art(cmd["art"]), self.state.art_slots
        if art.id in slots:
            slots[slots.index(art.id)] = slots[slot]
        slots[slot] = art.id
        return Result(True, f"{art.name} đã đặt ở phím {slot + 2}.")

    def _defeat(self, foe: dict, luck: float = 1) -> dict:
        now, kind = self.clock(), self._kind(foe)
        foe["back"] = now + kind.respawn
        loot = {"thoc": round(self.rng.randint(*kind.thoc) * (1 + self.stats.boon("chuot"))), "exp": 0, "gold": 0,
                "items": [key for key, odds in kind.drops.items() if self.rng.random() < self.stats.get_rare_drop_chance(odds) * luck]}
        alone = not self.fight                            # ở trận chung thì đêm, câu thơ, cổng là việc của dungeons.py
        if self._hunt["night"]:
            if kind.boss:
                if alone:
                    self._hunt["night"].fell_boss()
                self.state.aggression += 1
                self._active("goma_boss")
            elif alone:
                loot["orb"] = self._hunt["night"].drop(foe)
        elif self._hunt["verse"]:
            if kind.boss:
                self._verse_win(loot)
            elif alone:
                self._verse_word(self._hunt["verse"])
        elif self._hunt["floor"]:
            self._tower_defeat(kind, loot)
        elif self._hunt["maze"]:
            if alone:
                self._maze_defeat(kind)
        elif kind.boss:
            ground, day = data.GROUNDS[self.state.map_id], datetime.fromtimestamp(now).strftime("%Y-%m-%d")
            if self._hunt["line"] > 1:
                self.state.boss_lines[self._hunt["line"]] = foe["back"]
            else:
                setattr(self.state, ground.ready, foe["back"])
            self.state.aggression += 1
            self._active(ground.map)
            if getattr(self.state, ground.day) != day:
                setattr(self.state, ground.day, day)
                loot["gold"] = ground.gold
            if ground.title and ground.title not in self.state.titles:
                self.stats.award_title(ground.title)
                loot["title"] = ground.title
            if ground.relic and ground.relic not in self.state.wardrobe and self.rng.random() < self.stats.get_rare_drop_chance(ground.odds):
                loot["relic"] = ground.relic
                self.state.wardrobe.append(ground.relic)
        if kind.art:                                      # boss nào cũng rơi một trang bí kíp
            loot["pages"] = loot.get("pages", 0) + data.reward(1, self._hunt["mode"])
            self._add_item("bi_kip", loot["pages"])
        self.state.thoc += loot["thoc"]
        self.state.gold += loot["gold"]
        for key in loot["items"]:
            self._add_item(key, 1)
        loot["exp"], loot["strength"] = self._gain_exp(kind.exp), kind.strength
        self._pet_exp(kind.exp)
        if kind.strength:
            self.stats.practice("strength", kind.strength)
        if kind.archery and data.WEAPON_SKILL.get(self.stats.arm) == "archery":
            self.stats.practice("archery", kind.archery)
        self.state.beaten[kind.id] = self.state.beaten.get(kind.id, 0) + 1
        self._progress("hunt", kind.id)
        if kind.boss:
            self._drop_sign(kind, loot)
        return loot

    # ---- Tàng Kinh Các
    def _refresh_tower(self, now: float) -> None:
        """Sang ngày mới: leo lại từ tầng 1, boss lại cho trang phục. Rương chưa mở vẫn giữ."""
        day = datetime.fromtimestamp(now).strftime("%Y-%m-%d")
        if self.state.tower_day != day:
            self.state.tower_day, self.state.runs["tower"], self.state.tower_bosses = day, fresh_runs(), []
            self.dirty = True

    def _summon(self, indexes) -> None:
        if self.fight:
            self.fight.room.summon(indexes)
            return
        for index in indexes:
            foe = self._hunt["foes"][index]
            if foe["hp"] <= 0:
                self._rouse(index, foe, True)

    def _call_helpers(self) -> None:
        """Boss còn nửa máu thì gọi thêm quái (tầng nào có ghi trong data.Floor.helpers), chỉ một lần."""
        if self.fight:
            self.fight.room.call_helpers()
        elif not self._hunt["helped"]:
            self._hunt["helped"] = True
            self._summon(range(data.TOWER[self._hunt["floor"] - 1].helpers))

    def open_floor(self) -> None:
        """Boss của tầng đang đứng đã gục: cổng mở. Ở trận chung thì trận gọi hàm này cho mọi người trong nhóm."""
        hunt, state = self._hunt, self.state
        floor, mode, hunt["open"], self.dirty = hunt["floor"], hunt["mode"], True, True
        run = state.run("tower", mode)
        run["deep"] = max(run["deep"], min(len(data.TOWER), floor + 1))
        if floor == data.TOWER_KEEP and mode not in state.tower_passed:
            state.tower_passed.append(mode)

    def mend(self, part: float) -> int:
        """Trận chung hồi cho người này bấy nhiêu phần máu (ăn đào tiên). Trả về số máu hồi được."""
        hunt, top = self._hunt, data.max_hp(self.state.level)
        before, hunt["hp"] = hunt["hp"], min(top, hunt["hp"] + round(top * part))
        return hunt["hp"] - before

    def _tower_defeat(self, kind, loot: dict) -> None:
        """Phần quà riêng của tháp; ở trận chung thì gọi boss và mở cổng là việc của arena.Room."""
        hunt, state, mode = self._hunt, self.state, self._hunt["mode"]
        if not self.fight:
            *mobs, boss = hunt["foes"]
            if kind.boss:
                self.open_floor()
                for foe in mobs:
                    foe["hp"] = 0
            elif boss["hp"] <= 0 and all(foe["hp"] <= 0 for foe in mobs):
                self._summon([len(mobs)])
        if not kind.boss:
            return
        floor = hunt["floor"]
        state.aggression += 1
        self._active("tower_boss")
        if floor == data.TOWER_KEEP:
            self._active("tower")
            if data.MODES[mode].title:
                self.stats.award_title(data.TOWER_TITLE)
            if data.RELIC not in state.wardrobe and self.rng.random() < self.stats.get_rare_drop_chance(data.RELIC_ODDS) * data.MODES[mode].reward:
                loot["relic"] = data.RELIC
                state.wardrobe.append(data.RELIC)
        if floor in state.tower_bosses:                   # hôm nay boss này đã cho trang phục rồi
            return
        state.tower_bosses.append(floor)
        if data.TOWER[floor - 1].gift == "page":          # boss này cho thêm bí kíp thay vì trang phục
            loot["pages"] = data.reward(1, mode)
            return
        fresh = [key for key in data.TOWER_GEAR if key not in state.wardrobe]
        if fresh:
            loot["gear"] = self.rng.choice(fresh)
            state.wardrobe.append(loot["gear"])
            fresh.remove(loot["gear"])
        else:
            loot["gold"] += data.reward(data.TOWER_SPARE_GOLD, mode)
        if floor == data.TOWER_KEEP and not state.tower_prize:
            state.tower_prize, state.tower_picks, state.prize_modes["tower"] = True, self._three(fresh), mode

    def _three(self, fresh: list) -> list:
        """Ba món trong rương để người chơi chọn một, món hiếm được bày trước."""
        self.rng.shuffle(fresh)
        return sorted(fresh, key=lambda key: data.ITEMS[key].buy_thoc < data.TOWER_RARE)[:3]

    def _climb(self, cmd) -> Result:
        """Qua cổng lên tầng kế tiếp: không tốn Thể lực, hồi một phần máu."""
        hunt = self._need_hunt()
        if not hunt["floor"]:
            raise RuleError("Ở đây không có cổng lên.")
        if not hunt["open"]:
            raise RuleError("Hạ boss thì cổng mới mở.")
        if hunt["floor"] == len(data.TOWER):
            raise RuleError("Thang lên tầng trên còn đang dựng, hẹn bạn lần sau.")
        top = data.max_hp(self.state.level)
        spot, body = data.TOWER[hunt["floor"]], self._carry_pet(data.TOWER_HEAL)
        start = self._onward(spot.map, floor=hunt["floor"] + 1, hp=min(top, hunt["hp"] + round(top * data.TOWER_HEAL)), qi=max(hunt["qi"], data.QI_START), body=body)
        return Result(True, "", {"map": spot.map, "hunt": start})

    def _tower_pick(self, cmd) -> Result:
        """Mở rương quà phó bản: chọn một món trong tower_picks, kèm Thóc, Gold và nguyên liệu."""
        return self._open_chest("tower", data.TOWER_PRIZE, cmd.get("item", ""))

    def _open_chest(self, place: str, prize: dict, item: str) -> Result:
        """`place`: mã trong data.MODE_PLACES, chỗ PlayerState giữ rương chưa mở."""
        state = self.state
        if not getattr(state, f"{place}_prize"):
            raise RuleError("Chưa có quà phó bản.")
        left = [key for key in getattr(state, f"{place}_picks") if key not in state.wardrobe]
        if left and item not in left:
            raise RuleError("Hãy chọn một món trong rương.")
        if left:
            state.wardrobe.append(item)
        setattr(state, f"{place}_prize", False)
        setattr(state, f"{place}_picks", [])
        prize = data.mode_prize(prize, state.prize_modes[place]) if prize else state.phutu_chest
        state.thoc += prize["thoc"]
        state.gold += prize["gold"]
        for key, amount in prize["items"].items():
            self._add_item(key, amount)
        if place == data.VERSE_MAP:
            state.phutu_chest = {}
        name = f"{data.ITEMS[item].name}, " if left else ""
        return Result(True, f"Nhận {name}{data.fmt_money(prize['thoc'])} Thóc, {prize['gold']} Gold và nguyên liệu rèn!")

    def _blow(self, cmd) -> tuple:
        """Con quái vừa đánh và sát thương gốc của đòn `move`, theo tầng và mức độ khó."""
        kind, verse = self._kind(self._foe(cmd["foe"])), self._hunt["verse"]
        if verse and not kind.boss and not verse.furious(self._beat(), LATE):
            raise RuleError("Chuột chỉ chạy, không cắn.")
        if kind.art and cmd["move"] == kind.art:
            bless = self._hunt["foes"][cmd["foe"]].get("bless", "")
            return kind, data.BOSS_ARTS[kind.art][1] * data.MODES[self._hunt["mode"]].damage * (data.BLESS[bless].damage if bless else 1)
        return kind, kind.moves[cmd["move"]]

    def _soak(self, damage: float) -> int:
        """Sát thương thật sau khi trừ Phòng thủ và dao động một chút."""
        if self._hunt["night"]:
            damage *= 1 - self._hunt["night"].worth("giap") / 100
        return max(1, round(self.stats.get_damage_taken(damage) * self.rng.uniform(0.85, 1.15)))

    # ---- Mê Cung
    def _refresh_maze(self, now: float) -> None:
        """Sang ngày mới: quái đầy lại, cổng xáo lại, dấu cổng xóa hết. Rương Kho báu chưa mở vẫn giữ."""
        day, state = datetime.fromtimestamp(now).strftime("%Y-%m-%d"), self.state
        if state.maze_day != day:
            state.maze_day, state.runs["maze"], state.maze_gifts = day, fresh_runs(), []
            state.maze_secrets = []
            state.maze_tried = [0] * len(data.MAZE)
            self.dirty = True

    def _maze_plan(self, floor: int) -> tuple[int, int]:
        """(cổng đúng, cổng có đom đóm) của một tầng hôm nay: 0 cổng trái, 1 cổng phải. Mỗi người chơi, mỗi ngày một kiểu."""
        dice = random.Random(f"{self.state.maze_day}|{self.state.created_at}|{floor}")
        right = dice.randrange(2)
        return right, right if dice.random() < data.MAZE_HINT else 1 - right

    def _maze_marks(self, floor: int, right: int) -> list:
        """Dấu trên hai cổng: True đúng, False sai, None là chưa thử."""
        return [gate == right if self.state.maze_tried[floor - 1] >> gate & 1 else None for gate in (0, 1)]

    @property
    def _guide(self):
        """Cổng đúng, lối ẩn lấy theo người này: tổ trưởng lúc trận mở ra, đi một mình thì là mình."""
        return self.fight.room.guide if self.fight else self

    def clear_maze(self, boss: bool) -> None:
        """Quái của tầng Mê Cung này vừa sạch: hai cổng mở, tới hết ngày vẫn vắng quái."""
        floor, self._hunt["open"], self.dirty = self._hunt["maze"], True, True
        self.state.aggression += boss
        if boss:
            self._active("maze_boss")
        if floor not in self.state.maze_cleared:
            self.state.maze_cleared.append(floor)

    def _maze_defeat(self, kind) -> None:
        """Hết quái nhỏ thì boss ra (tầng cuối) hoặc hai cổng mở; tầng này vắng quái tới hết ngày."""
        hunt, floor = self._hunt, self._hunt["maze"]
        if any(foe["hp"] > 0 for foe in hunt["foes"]):
            return
        if hunt["secret"]:
            hunt["secret"]["pool"]["locked"] = False
            return
        if data.MAZE[floor - 1].boss and not kind.boss:
            self._summon([len(hunt["foes"]) - 1])
            return
        self.clear_maze(kind.boss)

    def _maze_gate(self, cmd) -> Result:
        """Bước vào một trong hai cổng: đúng thì đi tiếp (tầng cuối là Kho báu), sai thì về một tầng cũ bất kỳ."""
        hunt, state, last = self._need_hunt(), self.state, len(data.MAZE)
        mode, floor, gate = hunt["mode"], hunt["maze"], self._need_int(cmd["gate"], 0, 1)
        if not floor or hunt["secret"]:
            raise RuleError("Ở đây không có cổng Mê Cung.")
        if not hunt["open"]:
            raise RuleError("Hạ hết quái thì hai cổng mới mở.")
        guide, seat, qi = self._guide, self.fight, max(hunt["qi"], data.QI_START)
        right = gate == guide._maze_plan(floor)[0]
        guide.state.maze_tried[floor - 1] |= 1 << gate
        payload = {"right": right, "thoc": 0, "title": ""}
        if not right:
            goal = seat.room.rule.back if seat else self.rng.randrange(1, floor) if floor > 1 else 1
            return Result(True, "", {**payload, "map": data.MAZE_MAPS[goal - 1], "floor": goal,
                                     "hunt": self._onward(data.MAZE_MAPS[goal - 1], hp=hunt["hp"], qi=qi, maze=goal, body=self._carry_pet())})
        if floor in data.MAZE_GIFTS and floor not in state.maze_gifts:
            state.maze_gifts.append(floor)
            payload["thoc"] = data.reward(data.MAZE_GIFTS[floor], mode)
            state.thoc += payload["thoc"]
        if floor < last:
            top = data.max_hp(state.level)
            return Result(True, "", {**payload, "map": data.MAZE_MAPS[floor], "floor": floor + 1,
                                     "hunt": self._onward(data.MAZE_MAPS[floor], hp=min(top, hunt["hp"] + round(top * data.MAZE_HEAL)), qi=qi, maze=floor + 1,
                                                          body=self._carry_pet(data.MAZE_HEAL))})
        self.leave_fight()
        state.map_id, self._hunt = data.MAZE_ROOM, None
        self._active("maze")
        if data.MODES[mode].title and data.MAZE_TITLE not in state.titles:
            self.stats.award_title(data.MAZE_TITLE)
            payload["title"] = data.MAZE_TITLE
        if last not in state.maze_gifts and not state.maze_prize:
            state.maze_gifts.append(last)
            state.prize_modes["maze"] = mode
            state.maze_prize, state.maze_picks = True, self._three([key for key in data.TOWER_GEAR if key not in state.wardrobe])
        return Result(True, "", {**payload, "map": state.map_id, "floor": 0})

    def _maze_pick(self, cmd) -> Result:
        """Mở rương Kho báu."""
        return self._open_chest("maze", data.MAZE_PRIZE, cmd.get("item", ""))

    # ---- mê cung bí ẩn
    def _secret_plan(self, floor: int) -> tuple | None:
        """(loại, hạt giống bản đồ, chỗ giấu từ 0 tới 1) nếu hôm nay tầng này có lối ẩn."""
        dice = random.Random(f"{self.state.maze_day}|{self.state.created_at}|bí ẩn")
        span = data.SECRET_SPAN
        for group, kind in enumerate(dice.sample(list(data.SECRETS), len(data.MAZE) // span)):
            spot, plan = group * span + 1 + dice.randrange(span), (kind, dice.randrange(1 << 30), dice.random())
            if spot == floor:
                return plan
        return None

    def _fill_secret(self, kind: data.Secret, floor: int) -> None:
        """Bày quái và rương. Rương nào là bẫy thì mỗi lần vào xáo lại một lần."""
        spot, (small, large) = data.MAZE[floor - 1], kind.mobs
        foes = [(spot.mobs[0], True)] * small + [(spot.mobs[-1], True)] * large + [(spot.mobs[0], False)] * kind.ambush
        self.events = [event for event in self.events if event["kind"] != "foe_back"]
        self._hunt["foes"] = [{"kind": key, "hp": data.foe(key, floor, self._hunt["mode"]).hp if ready else 0, "back": 0.0} for key, ready in foes]
        self._hunt["secret"] = {"kind": kind.id, "day": self.state.maze_day, "chest": None, "done": False, "pool": {
            "until": self.clock() + kind.seconds if kind.seconds else 0.0, "locked": kind.guarded,
            "ranks": self.rng.sample(list(data.SECRET_RANKS), kind.chests) if kind.chests > 1 else ["thuong"]}}

    def _secret_here(self, floor: int) -> tuple | None:
        """Lối ẩn ở tầng này mà mình còn vào được. Đi theo tổ thì mỗi khu cũng chỉ lấy quà một lần một ngày."""
        plan, taken = self._guide._secret_plan(floor), self.state.maze_secrets
        if floor in taken or self._guide is not self and any((spot - 1) // data.SECRET_SPAN == (floor - 1) // data.SECRET_SPAN for spot in taken):
            return None
        return plan

    def _dive(self, kind: str, seed: int, floor: int, hp: int, qi: int, body=None) -> dict:
        """Vào mê cung bí ẩn, trả về những gì client cần để dựng bản đồ."""
        return {"map": data.SECRET_MAP, "kind": kind, "seed": seed, "floor": floor, "hunt": self._onward(data.SECRET_MAP, hp=hp, qi=qi, maze=floor, secret=kind, body=body, seed=seed)}

    def _secret_enter(self, _cmd) -> Result:
        hunt = self._need_hunt()
        floor = hunt["maze"]
        if not floor or hunt["secret"] or not (plan := self._secret_here(floor)):
            raise RuleError("Ở đây không có lối ẩn nào.")
        if not hunt["open"]:
            raise RuleError("Quái còn rình quanh đây, hạ hết rồi hãy chui vào.")
        return Result(True, "", self._dive(plan[0], plan[1], floor, hunt["hp"], max(hunt["qi"], data.QI_START), self._carry_pet()))

    def _need_secret(self) -> dict:
        secret = self._need_hunt()["secret"]
        if secret is None:
            raise RuleError("Ở đây không có rương nào.")
        return secret

    def _secret_open(self, cmd) -> Result:
        """Mở một rương. Mở nhầm rương bẫy thì quái nhảy ra, hạ hết mới lấy được phần quà ít ỏi bên trong."""
        secret, floor = self._need_secret(), self._hunt["maze"]
        kind, pool = data.SECRETS[secret["kind"]], secret["pool"]
        chest = self._need_int(cmd["chest"], 0, kind.chests - 1)
        if secret["done"]:
            raise RuleError("Rương quà đã mở rồi.")
        if pool["until"] and self.clock() > pool["until"]:
            raise RuleError("Hết giờ mất rồi!")
        if secret["chest"] not in (None, chest):
            raise RuleError("Chỉ được mở một rương thôi.")
        if pool["locked"]:
            raise RuleError("Hạ hết quái thì rương mới mở.")
        if self._guide is not self and secret["day"] == self.state.maze_day and self.state.maze_secrets and not self._secret_here(floor):
            raise RuleError("Hôm nay bạn đã lấy quà của một lối ẩn ở khu này rồi.")
        rank, first = pool["ranks"][chest], secret["chest"] is None
        secret["chest"] = chest
        if rank == "bay" and first and (not self.fight or self.fight.room.rule.spring(self.fight)):
            if not self.fight:
                pool["locked"] = True
                self._summon(range(sum(kind.mobs), len(self._hunt["foes"])))
            return Result(True, "Rương bẫy! Quái nhảy ra kìa!", {"trap": True, "rank": rank})
        secret["done"], rate = True, data.SECRET_RANKS[rank]
        prize = data.mode_prize(data.SECRET_PRIZES[(floor - 1) // data.SECRET_SPAN], self._hunt["mode"])
        loot = {"trap": False, "rank": rank, "thoc": round(prize["thoc"] * rate), "gold": int(prize["gold"] * rate),
                "items": {} if rank == "bay" else dict(prize["items"])}
        self.state.thoc += loot["thoc"]
        self.state.gold += loot["gold"]
        for key, amount in loot["items"].items():
            self._add_item(key, amount)
        if floor not in self.state.maze_secrets and secret["day"] == self.state.maze_day:       # chơi qua nửa đêm thì lối ẩn của ngày mới vẫn còn
            self.state.maze_secrets.append(floor)
        return Result(True, "", loot)

    def _secret_leave(self, _cmd) -> Result:
        """Quay về tầng có lối ẩn. Chưa mở được rương thì trong ngày vẫn vào lại được."""
        self._need_secret()
        hunt, floor = self._hunt, self._hunt["maze"]
        plan = self._guide._secret_plan(floor)
        start = self._onward(data.MAZE_MAPS[floor - 1], hp=hunt["hp"], qi=max(hunt["qi"], data.QI_START), maze=floor, body=self._carry_pet())
        if plan and self.fight:                           # ra đúng chỗ đã chui vào
            self.fight.put(*labyrinth.nook_of(floor, plan[2], self.fight.room.field.blocked))
        return Result(True, "", {"map": data.MAZE_MAPS[floor - 1], "nook": plan[2] if plan else None, "hunt": start})

    # ---- Gò Ma Đêm Trăng
    def _need_night(self) -> Night:
        night = self._need_hunt()["night"]
        if night is None:
            raise RuleError("Hãy tới Gò Ma trước đã.")
        return night

    def _mound_heal(self, amount: float, steal=False) -> None:
        """Hồi máu, phần lẻ để dành. Hút máu thì mỗi giây có mức trần."""
        hunt, night, top = self._hunt, self._hunt["night"], data.max_hp(self.state.level)
        if steal:
            amount = min(amount, top * data.MOUND_STEAL - night.stolen)
            night.stolen += amount
        whole, hunt["mend"] = divmod(hunt.get("mend", 0.0) + max(0.0, amount), 1)
        hunt["hp"] = min(top, hunt["hp"] + int(whole))

    def _mound_step(self, cmd) -> Result:
        """Client đã chơi thêm `seconds` giây và vừa nhặt các đốm `orbs`. Trả về quái mới ra và tình hình của đêm."""
        self._judged()
        night, seconds, orbs = self._need_night(), cmd["seconds"], cmd["orbs"]
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not 0 <= seconds < 60 or not isinstance(orbs, list) or not all(isinstance(orb, int) for orb in orbs):
            raise RuleError("Dữ liệu lệnh không hợp lệ.")
        if night.offer:                                   # đang chờ chọn bùa thì đêm đứng yên
            return Result(True, "", {"came": [], "hp": self._hunt["hp"], **night.status(), "title": "", "goal": False})
        before = night.time
        night.collect(orbs)
        came = night.advance(seconds, self.clock())
        return Result(True, "", {"came": came, **self.mound_pass(night.time - before), "hp": self._hunt["hp"], **night.status()})

    def mound_pass(self, seconds: float) -> dict:
        """Đêm của mình vừa trôi thêm bấy nhiêu giây: hồi máu, bày bùa, ghi kỷ lục, đủ giờ thì trao quà."""
        night, state, top = self._hunt["night"], self.state, data.max_hp(self.state.level)
        self._mound_heal(top * night.worth("duong_sinh") / 100 * seconds)
        if night.raise_level():                           # bùa nào cũng tối đa rồi
            self._mound_heal(top * 0.2)
        if int(night.time) > state.goma_best.get(night.mode, 0):
            state.goma_best[night.mode], self.dirty = int(night.time), True
        news = {"title": "", "goal": False}
        if not night.won and night.time >= data.MOUND_GOAL:
            night.won = news["goal"] = True
            news["title"] = self._mound_win(night.mode)
        return news

    def _mound_win(self, mode: str) -> str:
        """Trụ đủ giờ: trao danh hiệu và rương mỗi ngày một lần. Trả về danh hiệu nếu vừa được trao."""
        state, day = self.state, datetime.fromtimestamp(self.clock()).strftime("%Y-%m-%d")
        self._active("goma")
        if state.goma_day != day and not state.goma_prize:
            state.goma_day, state.goma_prize, state.prize_modes[data.MOUND_MAP] = day, True, mode
            state.goma_picks = self._three([key for key in data.TOWER_GEAR if key not in state.wardrobe])
        if not data.MODES[mode].title or data.MOUND_TITLE in state.titles:
            return ""
        self.stats.award_title(data.MOUND_TITLE)
        return data.MOUND_TITLE

    def _mound_charm(self, cmd) -> Result:
        """Chọn một trong ba lá bùa đang bày."""
        night, seat = self._need_night(), self.fight
        if not (seat.room.rule.choose(seat, cmd["charm"]) if seat else night.choose(cmd["charm"])):
            raise RuleError("Không có lá bùa này.")
        return Result(True, f"{data.CHARMS[cmd['charm']].name} bậc {night.charms[cmd['charm']]}!", night.status())

    def _mound_hit(self, cmd) -> Result:
        """Bùa tự đánh tới nhịp: `targets` là các quái trong tầm. Không có con nào thì vẫn tính nhịp mới."""
        self._judged()
        night, key, targets, foes = self._need_night(), cmd["charm"], cmd["targets"], self._hunt["foes"]
        charm, rank = data.CHARMS[key], night.charms.get(key, 0)
        if not rank or not charm.rest:
            raise RuleError("Bạn chưa có lá bùa này.")
        if not isinstance(targets, list) or len(targets) > charm.targets[rank - 1] or len(set(targets)) != len(targets):
            raise RuleError("Mục tiêu không hợp lệ.")
        found = [(index, foes[self._need_int(index, 0, len(foes) - 1)]) for index in targets]
        if not night.ready(key):
            raise RuleError("Bùa chưa tới nhịp.")
        power, hits = self.stats.best_power * charm.power[rank - 1], []
        for index, foe in found:
            if foe["hp"] > 0:                             # có con vừa tan theo boss
                hits.append(self._wound(index, foe, power, 0))
        return Result(True, "", {"hits": hits, "qi": self._hunt["qi"]})

    def _goma_pick(self, cmd) -> Result:
        """Mở rương Gò Ma."""
        return self._open_chest(data.MOUND_MAP, data.MOUND_PRIZE, cmd.get("item", ""))

    # ---- Phu Tử Trận
    def _need_verse(self) -> Verse:
        verse = self._need_hunt()["verse"]
        if verse is None:
            raise RuleError("Hãy tới Phu Tử Trận trước đã.")
        return verse

    def _verse_news(self) -> dict:
        """Tình hình câu thơ, kèm theo mọi đòn đánh ở Phu Tử Trận."""
        verse = self._hunt["verse"]
        return {"verse": verse.status(self._beat())} if verse else {}

    def _verse_ask(self, cmd) -> Result:
        """Hỏi Thầy Đồ: nghe câu thơ xáo chữ, hoặc xin gợi ý chữ kế tiếp (`hint`)."""
        verse = self._need_verse()
        if verse.solved:
            raise RuleError("Câu thơ đã xếp xong rồi.")
        if cmd.get("hint") is True and not verse.reveal():
            raise RuleError("Thầy Đồ hết gợi ý rồi, con tự nhớ lại nhé.")
        return Result(True, "", {"line": " ".join(verse.names), **self._verse_news()})

    def _verse_word(self, verse: Verse) -> None:
        """Vừa hạ đúng một chữ. Liền mạch cả câu thì đàn chuột cõng câu khác ra; đủ data.VERSE_LINES câu thì tới boss."""
        if not verse.fell():
            return
        self.state.phutu_solved[verse.mode] = self.state.phutu_solved.get(verse.mode, 0) + 1
        if verse.solved:
            self._summon([len(verse.foes) - 1])
            return
        verse.deal(draw_line(verse.mode, self.state.phutu_seen, self.rng))
        for index, foe in enumerate(verse.foes[:-1]):
            self._emit("foe_back", foe=index, hp=foe["hp"], bless="")

    def _verse_win(self, loot: dict) -> None:
        """Hạ Trạng Chuột: tính giờ, xếp hạng, bỏ phần quà hôm nay chưa nhận vào rương."""
        verse, state, now = self._hunt["verse"], self.state, self.clock()
        mode, seconds, day = verse.mode, max(1, math.ceil(now - verse.begun)), datetime.fromtimestamp(now).strftime("%Y-%m-%d")
        rank, best, fresh = data.verse_rank(mode, seconds), state.phutu_best.get(mode, 0), 0
        state.aggression += 1
        self._active("phutu")
        if state.phutu_day != day:
            state.phutu_day, state.phutu_rank, state.phutu_clean = day, 0, False
        if rank > state.phutu_rank:
            fresh, more = rank - state.phutu_rank, data.verse_prize(mode, state.phutu_rank, rank)
            old = state.phutu_chest if state.phutu_prize else {"thoc": 0, "gold": 0, "items": {}}      # rương cũ chưa mở thì cộng dồn
            state.phutu_chest = {"thoc": old["thoc"] + more["thoc"], "gold": old["gold"] + more["gold"],
                                 "items": {key: old["items"].get(key, 0) + more["items"].get(key, 0) for key in {**old["items"], **more["items"]}}}
            if state.phutu_rank < data.VERSE_GEAR_RANK <= rank:
                state.phutu_picks = self._three([key for key in data.TOWER_GEAR if key not in state.wardrobe])
            state.phutu_prize, state.phutu_rank, state.prize_modes[data.VERSE_MAP] = True, rank, mode
        if not best or seconds < best:
            state.phutu_best[mode] = seconds
        loot["verse"] = {"seconds": seconds, "rank": rank, "fresh": fresh, "record": bool(best) and seconds < best, "mistakes": verse.mistakes, "iq": 0,
                         "lines": [(line, POEMS[mode][line]) for line in verse.past]}
        if not verse.mistakes and not state.phutu_clean:
            state.phutu_clean, loot["verse"]["iq"] = True, data.VERSE_IQ
            self.stats.add_skill_progress("iq", 100 * data.VERSE_IQ)
        if data.MODES[mode].title and data.VERSE_TITLE not in state.titles:
            self.stats.award_title(data.VERSE_TITLE)
            loot["title"] = data.VERSE_TITLE

    def _phutu_pick(self, cmd) -> Result:
        """Mở rương Phu Tử Trận."""
        return self._open_chest(data.VERSE_MAP, {}, cmd.get("item", ""))

    def _hurt(self, cmd) -> Result:
        """Người chơi trúng đòn `move` của một con quái."""
        self._judged()
        hunt, now = self._need_hunt(), self._beat()
        kind, damage = self._blow(cmd)
        if 0 < hunt["safe"] - now <= data.HUNT_SAFE + 0.01:      # nới cho sai số làm tròn
            raise RuleError("Vừa trúng đòn xong.")
        hunt["safe"] = now + data.HUNT_SAFE
        damage = self._soak(damage * (1 - self.stats.boon("heo")))
        hunt["hp"] = max(0, hunt["hp"] - damage)
        fallen, qi, words = hunt["hp"] == 0, self._gain_qi("hurt") or hunt["qi"], f"{kind.name} đánh bạn choáng váng! Bà con dìu về Chợ Làng nghỉ."
        home = fallen and kind.tame > 0                   # Vườn Quýt: chỉ về lại cổng vườn, nghỉ một chút là khỏe
        if home:
            hunt["hp"], hunt["safe"], fallen = data.max_hp(self.state.level), now + 2, False
            words = "Heo húc choáng váng! Bá hộ dìu bạn ra cổng vườn nghỉ, giờ khỏe lại rồi."
        if hunt["night"]:
            words = f"Bạn trụ được {data.fmt_time(hunt['night'].time)}, hạ {hunt['night'].kills} quái. Bà con dìu về Chợ Làng nghỉ."
        if hunt["verse"]:
            words = f"Bạn giải được {len(hunt['verse'].past)}/{data.VERSE_LINES} câu thơ. Bà con dìu về Chợ Làng nghỉ."
        if fallen:                                        # thua không mất gì, chỉ phải quay lại từ chợ
            self._hunt, self.state.map_id, self.pk = None, "market", False
        return Result(True, words if fallen or home else "",
                      {"damage": damage, "hp": hunt["hp"], "fallen": fallen, "home": home, "qi": qi})

    def _forge(self, cmd) -> Result:
        weapon = cmd["weapon"]
        if weapon not in data.WEAPONS or weapon not in self.state.wardrobe:
            raise RuleError("Bạn chưa có vũ khí này.")
        rank = self.state.forged.get(weapon, 0)
        if rank >= len(data.FORGE):
            raise RuleError("Vũ khí đã rèn tới bậc cao nhất.")
        if rank >= self.stats.forge_top:
            raise RuleError(f"Muốn rèn lên bậc {rank + 1} thì phải dựng lại {data.PROJECTS['lo_ren'].name} ở Bờ Sông Luyện Võ.")
        needs, thoc = data.FORGE[rank]
        for key, amount in needs.items():
            if self.state.count(key) < amount:
                raise RuleError(f"Không đủ {data.ITEMS[key].name}.")
        self._pay(thoc=self.stats.get_forge_cost(thoc))
        for key, amount in needs.items():
            self._take_item(key, amount)
        before = {key for key in data.ARTS if self.stats.art_rank(key)}
        self.state.forged[weapon] = rank + 1
        self.state.crafted += 1
        opened = [key for key in data.ARTS if self.stats.art_rank(key) and key not in before]
        self._fill_art_slots()
        note = "".join(f" Mở võ công {data.ARTS[key].name}!" for key in opened)
        return Result(True, f"{data.ITEMS[weapon].name} đã lên bậc {rank + 1}!{note}", {"arts": opened})

    # ================================================== tập võ
    def _train(self, cmd) -> Result:
        """Tập với một món đồ ở Bờ Sông Luyện Võ: "bag0", "bag1", "rack", "dummy"..."""
        gains = data.TRAIN[cmd["tool"].rstrip("0123456789")]
        if self.state.map_id != "dojo":
            raise RuleError("Hãy tới Bờ Sông Luyện Võ để tập.")
        now, cost = self.clock(), data.STAMINA_COST["train"]
        if 0 <= now - self._trained_at < data.TRAIN_REST:
            raise RuleError("")                       # bấm nhanh quá thì lặng lẽ bỏ qua
        self._need_stamina(cost)
        self.stats.consume_stamina(cost)
        self._trained_at = now
        before = self.state.training_points // data.TRAIN_STEP
        self.state.training_points += data.TRAIN_POINTS
        self.state.stamina_max += self.state.training_points // data.TRAIN_STEP - before
        if self.fight:                            # đang bật PK thì người đứng gần cũng thấy mình tập
            self.fight.room.tell({"kind": "train", "who": self.fight.id, "tool": cmd["tool"]}, but=self.fight)
        return Result(True, "", {"gains": {key: self.stats.practice(key, amount) for key, amount in gains.items()}})

    def _ranks(self, cmd) -> Result:
        """Thứ hạng trên Bảng Vàng Ghi Danh (`village`) hoặc Bia Thi Sĩ (`poets`)."""
        return Result(True, "", {"pages": ranking.BOARDS[cmd["board"]](self.stats)})

    # ================================================== Bá hộ Tèo
    def _boar(self, _cmd) -> Result:
        """Nộp thịt heo rừng cho Bá hộ Tèo, mỗi ngày một lần."""
        state, day = self.state, datetime.fromtimestamp(self.clock()).strftime("%Y-%m-%d")
        if state.map_id != "orchard":
            raise RuleError("Hãy tới Vườn Quýt gặp Bá hộ Tèo.")
        if state.boar_day == day:
            raise RuleError("Hôm nay bạn đã nộp thịt rồi, mai ghé lại nhé.")
        if state.count("thit_heo_rung") < data.BOAR_MEAT:
            raise RuleError(f"Cần {data.BOAR_MEAT} Thịt heo rừng, bạn mới có {state.count('thit_heo_rung')}.")
        self._take_item("thit_heo_rung", data.BOAR_MEAT)
        state.boar_day = day
        items, (base, more) = dict(data.BOAR_ITEMS), data.BOAR_THOC
        if self.rng.random() < data.BOAR_FEATHER:
            items["long_ga"] = 1
        fresh = [key for key in data.TOWER_GEAR if key not in state.wardrobe]
        gear = self.rng.choice(fresh) if self.rng.random() < data.BOAR_GEAR and fresh else ""
        if gear:
            state.wardrobe.append(gear)
        for key, amount in items.items():
            self._add_item(key, amount)
        thoc = base + more * (state.level - 1)
        state.thoc += thoc
        return Result(True, "", {"thoc": thoc, "items": items, "gear": gear})

    def _stat_test(self, cmd) -> Result:
        """Bấm thử: IQ +35%, Thể lực -10, mặc tạm một món tăng Sang trọng, ưu tiên món tăng cả Tấn công. `undo` trả lại như cũ."""
        if not self.cheats:
            raise RuleError("Lệnh không tồn tại.")
        state = self.state
        if cmd.get("undo"):
            if self._untested:
                state.skills["iq"] = self._untested["iq"]
                state.stamina, state.stamina_at = self._untested["stamina"]
                state.equipped.update(self._untested["equipped"])
                self._untested = None
            return Result(True)
        if self._untested is None:
            self._untested = {"iq": dict(state.skills["iq"]), "stamina": (state.stamina, state.stamina_at),
                              "equipped": dict(state.equipped)}
        self.stats.add_skill_progress("iq", 35)
        if not self.stats.consume_stamina(10):
            self.stats.recover_stamina(state.stamina_max)
        worn = state.equipped

        def better(key: str) -> tuple[int, int]:       # (Tấn công, Sang trọng) hơn món đang mặc bao nhiêu
            old = worn[data.ITEMS[key].slot]
            now, new = (data.gear_values(entry, state.forged.get(entry, 0)) for entry in (old, key))
            return new[0] - now[0], new[2] - now[2]

        choices = [key for key in data.GEAR if better(key)[0] >= 0 and better(key)[1] > 0]
        if choices:                                    # món chưa sở hữu cũng thử được, đóng bảng là trả lại
            item = data.ITEMS[max(choices, key=lambda key: (better(key)[0] > 0, better(key)[1]))]
            worn[item.slot] = item.id
            if item.full:
                worn["bottom"] = ""
        else:                                          # đã thử hết thì quay lại bộ đồ ban đầu
            worn.update(self._untested["equipped"])
        return Result(True)

    def _cheat(self, cmd) -> Result:
        """Lệnh thử gõ trong khung Trò chuyện (xem client/windows.py). Thay đổi thật và được lưu lại."""
        if not self.cheats:
            raise RuleError("Lệnh không tồn tại.")
        state, what, amount = self.state, cmd["what"], cmd.get("amount")
        if what in ("thoc", "gold"):
            limit = data.CHEAT_MONEY
            if isinstance(amount, bool) or not isinstance(amount, int) or not -limit <= amount <= limit:
                raise RuleError(f"Số tiền phải từ -{data.fmt_money(limit)} đến {data.fmt_money(limit)}.")
            setattr(state, what, max(0, min(limit, getattr(state, what) + amount)))
            return Result(True, f"Bạn đang có {data.fmt_money(getattr(state, what))} {'Thóc' if what == 'thoc' else 'Gold'}.")
        if what == "level":
            if isinstance(amount, bool) or not isinstance(amount, int) or not state.level < amount <= data.MAX_LEVEL:
                raise RuleError(f"Chỉ tăng cấp được, cao nhất là {data.MAX_LEVEL}. Bạn đang ở cấp {state.level}.")
            while state.level < amount:
                state.level += 1
                self.stats.level_up()
            state.exp = 0
            self._give_level_clothes()
            return Result(True, f"Đã lên cấp {state.level}.")
        if what == "forge":                               # rèn thẳng lên bậc này mọi vũ khí đang có
            rank = self._need_int(amount, 0, len(data.FORGE))
            owned = [key for key in data.WEAPONS if key and key in state.wardrobe]
            if not owned:
                raise RuleError("Bạn chưa có vũ khí nào.")
            state.forged.update(dict.fromkeys(owned, rank))
            state.forged = {key: value for key, value in state.forged.items() if value}
            self._fill_art_slots()
            return Result(True, f"{len(owned)} vũ khí đã ở bậc {rank}.")
        if what == "pet":                                 # đưa thú cưng đang dắt theo tới cấp này
            if self.stats.pet is None:
                raise RuleError("Hãy dắt theo một thú cưng trước đã.")
            pet, level = self.stats.pet.id, self._need_int(amount, 1, state.level)
            self._pet_entry(pet).update(lv=level, exp=0, fed=data.PET_FULL)
            return Result(True, f"{state.pet_name(pet)} đang ở cấp {level}.")
        if what == "stamina":
            self.stats.recover_stamina(state.stamina_max)
            return Result(True, "Đã hồi đầy Thể lực.")
        if what == "floor":
            if state.level < data.TOWER_LEVEL:
                raise RuleError(f"Cần đạt cấp {data.TOWER_LEVEL}, gõ /cap {data.TOWER_LEVEL} trước nhé.")
            state.tower_floor = max(state.tower_floor, self._need_int(amount, 1, len(data.TOWER)))
            return Result(True, f"Đã mở tới tầng {state.tower_floor}.", {"map": data.TOWER[amount - 1].map})
        if what == "maze":                                # tới thẳng một tầng Mê Cung
            if state.level < data.MAZE_LEVEL:
                raise RuleError(f"Cần đạt cấp {data.MAZE_LEVEL}, gõ /cap {data.MAZE_LEVEL} trước nhé.")
            self._maze_pass = self._need_int(amount, 1, len(data.MAZE))
            return Result(True, f"Đang tới tầng {amount} Mê Cung.", {"map": data.MAZE_MAPS[amount - 1]})
        if what == "secret":                              # vào thẳng một loại mê cung bí ẩn, quái theo cấp của mình
            if state.level < data.MAZE_LEVEL:
                raise RuleError(f"Cần đạt cấp {data.MAZE_LEVEL}, gõ /cap {data.MAZE_LEVEL} trước nhé.")
            kind = list(data.SECRETS)[self._need_int(amount, 1, len(data.SECRETS)) - 1]
            floor = max(spot for spot, entry in enumerate(data.MAZE, 1) if entry.level <= state.level)
            return Result(True, "", self._dive(kind, self.rng.randrange(1 << 30), floor, 0, data.QI_START))
        if what == "gear":                                # nhận luôn một món trang phục (Xưởng hình)
            item = data.ITEMS[cmd["item"]]
            if item.kind != "cosmetic":
                raise RuleError("Món này không mặc được.")
            if item.id not in state.wardrobe:
                state.wardrobe.append(item.id)
            return Result(True, f"Đã cho {item.name} vào tủ đồ.")
        if what == "no_gear":                             # món tự làm vừa bị xóa khỏi Xưởng hình
            state.wardrobe = [key for key in state.wardrobe if key != cmd["item"]]
            state.equipped.update({slot: "" for slot, key in state.equipped.items() if key == cmd["item"]})
            return Result(True)
        if what == "ripe":
            now, count = self.clock(), 0
            for plot in state.plots:
                if plot.crop and plot.status(now) != "ready":
                    plot.watered_at, plot.ready_at, count = plot.watered_at or now, now, count + 1
            for trap in state.traps:                      # lợp ở Bến Thuyền cũng đầy luôn
                trap["ready_at"] = min(trap["ready_at"], now)
            state.orchard = [min(ready, now) for ready in state.orchard]       # cây quýt cũng ra trái lại
            return Result(True, f"{count} ô đất đã chín." if count else "Không có cây nào đang lớn.")
        if what == "mound":                               # đang ở Gò Ma: tua tới phút này
            night = self._need_night()
            for eve in (night, *([self.fight.room.tale] if self.fight else [])):
                eve.time = max(eve.time, 60.0 * self._need_int(amount, 1, 60) - 1)
                eve.bosses = max(eve.bosses, int(eve.time // data.MOUND_BOSS_EVERY))
            return Result(True, f"Gò Ma đã tới phút {amount}.")
        if what == "verse":                               # đang ở Phu Tử Trận: xem câu thơ đúng
            return Result(True, f"Đáp án: {self._need_verse().line}")
        if what == "buddy":                               # thử đánh nhiều người: gọi một bạn máy vào trận chung
            seat = self._need_seat()
            mine = [bot for bot in seat.room.bots if bot.leader is seat]
            for bot in mine:
                bot.quit()
            return Result(True, f"{mine[0].name} về rồi." if mine else f"{Buddy(seat).name} tới đánh cùng bạn. Gõ lần nữa để bạn ấy về.")
        if what == "rival":                               # tập PK: gọi một đối thủ máy, 1 dễ, 2 thường, 3 khó, 0 là cho về
            seat, level = self._need_rival_seat(), self._need_int(amount, 0, len(data.MODES))
            for bot in [bot for bot in seat.room.bots if bot.leader is seat and isinstance(bot, Rival)]:
                bot.quit()
            if not level:
                return Result(True, "Đối thủ về rồi.")
            mode = list(data.MODES)[level - 1]
            return Result(True, f"{Rival(seat, mode).name} (mức {data.MODES[mode].name}) tới thách đấu! Thủ thế đi.")
        if what == "sky":                                 # vặn đồng hồ trời tới lượt kế tiếp có kiểu trời này
            kind, now = list(data.SKIES)[self._need_int(amount, 1, len(data.SKIES)) - 1], self.clock()
            turns = data.skies(now + state.sky_shift + data.SKY_SECONDS, 3 * len(data.SKY_BAG))
            state.sky_shift = next(begin for sky, begin in turns if sky.id == kind) - now
            return Result(True, f"Nông Trại đang {data.SKIES[kind].name.lower()}.")
        if what == "sign":                                # vặn đồng hồ canh tới đầu canh này
            now, turn, lap = self.clock(), self._need_int(amount, 1, len(data.SIGNS)) - 1, data.SIGN_SECONDS * len(data.SIGNS)
            self.stats.sign_shift = (turn * data.SIGN_SECONDS - now) % lap
            sign = self.stats.sign[0]
            return Result(True, f"Đang là canh {sign.hour}, con {sign.animal}." + ("" if self.stats.sign_giver(sign.id) else " Chưa ai có linh phù này, bấm K để thỉnh."))
        if what == "village":                             # xem thử làng trước và sau khi dựng lại; tắt game là trở về như thật
            if state.real_built is None:
                state.real_built = list(state.built)
                state.built = [] if state.project is None else list(data.PROJECTS)
                word = "trước" if not state.built else "sau"
                return Result(True, f"Đang xem thử làng {word} khi dựng lại. Gõ lần nữa để trở về như cũ.", {"built": list(state.built)})
            state.built, state.real_built = state.real_built, None
            return Result(True, "Làng đã trở về như cũ.", {"built": list(state.built)})
        raise RuleError("Không có lệnh này.")

    # ================================================== nhiệm vụ ngày
    def _refresh_quests(self, now: float) -> None:
        moment = datetime.fromtimestamp(now)
        day = moment.strftime("%Y-%m-%d")
        if self.state.quest_day == day and self.state.quests:
            return
        self.state.quest_day = day
        self.state.quests = {key: {"progress": 0, "claimed": False}
                             for key in data.daily_quests(self.state.level, moment.toordinal())}
        self.state.quest_bonus = False
        self.dirty = True

    def _progress(self, event: str, target: str, amount: int = 1) -> None:
        for key, entry in self.state.quests.items():
            quest = data.QUESTS[key]
            if quest.event != event or (quest.target and quest.target != target):
                continue
            before = entry["progress"]
            entry["progress"] = min(quest.count, before + amount)
            if before < quest.count <= entry["progress"]:
                self._emit("quest_done", quest=key)

    # ---- 12 con giáp
    def _run_signs(self, now: float) -> float:
        """Xem canh nào, ai trong làng có linh phù, báo khi sang canh có bùa. Trả về gà, bò làm nhanh thêm mấy phần.

        Bùa Dê và bùa Gà tính theo từng giây đang chơi; quãng tắt game thì không.
        """
        stats, spent = self.stats, now - self._canh_at if self._canh_at is not None else 0.0
        self._canh_at = now
        if self.world:
            self.world.enter(self)
            stats.neighbours = self.world.signs(now)
        sign, _left = stats.sign
        giver = stats.sign_giver(sign.id)
        if self._canh != (sign.id, bool(giver)):
            if self._canh and giver:
                self._emit("sign", sign=sign.id, giver=giver)
            self._canh = sign.id, bool(giver)
        if not 0 < spent < 5:
            return 0.0
        if more := stats.boon("de"):
            self._rest = 0.0 if stats.stamina >= self.state.stamina_max else self._rest + spent * more / data.STAMINA_SECONDS
            if whole := int(self._rest + 1e-6):           # bù sai số cộng dồn của số thực
                stats.recover_stamina(whole)
                self._rest, self.dirty = max(0.0, self._rest - whole), True
        return stats.boon("ga")

    def _own_sign(self, key: str) -> None:
        self.state.signs.append(key)
        self.dirty = True
        if self.world:
            self.stats.neighbours = self.world.signs(self.clock(), fresh=True)

    def _sign_buy(self, cmd) -> Result:
        """Thỉnh một linh phù con giáp bằng Gold."""
        sign = data.SIGNS.get(cmd["sign"])
        if sign is None:
            raise RuleError("Không có con giáp này.")
        if sign.id in self.state.signs:
            raise RuleError(f"Bạn đã có linh phù {sign.animal} rồi.")
        self._pay(gold=sign.gold)
        self._own_sign(sign.id)
        return Result(True, f"Đã thỉnh linh phù {sign.animal}! Cứ tới canh {sign.hour} là cả làng cùng được hưởng.")

    def _drop_sign(self, kind, loot: dict) -> None:
        """Boss vừa gục có thể rơi một linh phù mình chưa có."""
        odds = data.SIGN_ODDS[kind.id in (*data.LAST_BOSSES, data.TOWER[-1].boss)]
        missing = [key for key in data.SIGNS if key not in self.state.signs]
        if odds and missing and self.rng.random() < odds:
            loot["sign"] = self.rng.choice(missing)
            self._own_sign(loot["sign"])

    # ---- Bảng năng động
    def _refresh_active(self, now: float) -> None:
        """Sang ngày mới: điểm về 0, quà lại đổi được từ đầu."""
        state, day = self.state, datetime.fromtimestamp(now).strftime("%Y-%m-%d")
        if state.active_day != day:
            state.active_day, state.active, state.active_spent, state.active_taken = day, {}, 0, []
            self.dirty = True

    def _active(self, key: str) -> None:
        """Vừa xong một việc trên Bảng năng động; đủ số lần trong ngày rồi thì thôi. Khu không có trong bảng thì bỏ qua."""
        task, state = data.TASKS.get(key), self.state
        self._refresh_active(self.clock())
        if task and state.active.get(key, 0) < task.times:
            state.active[key] = state.active.get(key, 0) + 1
            self._emit("active", points=task.points, total=state.active_points)

    def _active_pick(self, cmd) -> Result:
        """Đổi điểm năng động lấy phần quà thứ `gift`."""
        state, index = self.state, self._need_int(cmd["gift"], 0, len(data.ACTIVE_GIFTS) - 1)
        cost, prize = data.ACTIVE_GIFTS[index]
        if index in state.active_taken:
            raise RuleError("Phần quà này hôm nay bạn đã đổi rồi.")
        if state.active_points < cost:
            raise RuleError(f"Còn thiếu {cost - state.active_points} điểm năng động.")
        state.active_taken.append(index)
        state.active_spent += cost
        state.thoc += prize["thoc"]
        state.gold += prize["gold"]
        for key, amount in prize["items"].items():
            self._add_item(key, amount)
        return Result(True, f"Đã đổi {data.prize_words(prize)}!")

    def _quest_claim(self, cmd) -> Result:
        entry = self.state.quests.get(cmd["quest"])
        if entry is None:
            raise RuleError("Nhiệm vụ này không còn hôm nay.")
        quest = data.QUESTS[cmd["quest"]]
        if entry["claimed"]:
            raise RuleError("Bạn đã nhận thưởng rồi.")
        if entry["progress"] < quest.count:
            raise RuleError("Nhiệm vụ chưa hoàn thành.")
        entry["claimed"] = True
        self.state.thoc += quest.thoc
        self.state.gold += quest.gold
        exp = self._gain_exp(quest.exp)
        self.stats.practice("fame", data.PRACTICE["quest"])
        return Result(True, f"Nhận {quest.thoc} Thóc, {exp} EXP!")

    def _quest_bonus(self, cmd) -> Result:
        if self.state.quest_bonus:
            raise RuleError("Bạn đã nhận thưởng thêm hôm nay.")
        if not all(entry["claimed"] for entry in self.state.quests.values()):
            raise RuleError("Hãy nhận thưởng đủ 3 nhiệm vụ trước.")
        self.state.quest_bonus = True
        self.state.gold += data.ALL_QUESTS_GOLD
        return Result(True, f"Nhận thêm {data.ALL_QUESTS_GOLD} Gold!")

    # ================================================== khác
    def _travel(self, cmd) -> Result:
        if cmd["map"] not in data.MAPS:
            raise RuleError("Khu vực này chưa mở.")
        if self.fight and self.fight.on_stage:
            raise RuleError("Đang ở trên sàn đấu, bỏ cuộc (G) rồi hãy đi.")
        if cmd["map"] == data.ARENA_MAP and not self.world:
            raise RuleError("Đấu Trường chưa mở.")
        if self.fight and (stay := self.fight.clash_at + data.PK_STAY - self.fight.room.time) > 0:
            raise RuleError(f"Đang đánh nhau, {math.ceil(stay)} giây nữa mới rời khu được.")
        ground = data.GROUNDS.get(cmd["map"])
        if ground and self.state.level < ground.level:
            raise RuleError(f"Cần đạt cấp {ground.level} để vào {ground.name}.")
        if ground and ground.alone and (wait := self.state.boss_wait(ground.map, self.clock())):
            raise RuleError(f"{data.FOES[ground.foes[-1]].name} đi vắng, chừng {math.ceil(wait / 60)} phút nữa mới về hang.")
        mode = cmd.get("mode") or ""                      # mức độ khó, bỏ trống là mức chọn lần trước
        if mode and mode not in data.MODES:
            raise RuleError("Không có mức độ này.")
        floor = data.TOWER_MAPS.index(cmd["map"]) + 1 if cmd["map"] in data.TOWER_MAPS else 0
        if floor and self.state.level < data.TOWER_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.TOWER_LEVEL} để vào Tàng Kinh Các.")
        if floor and not self.state.tower_opens(floor, mode):
            raise RuleError(f"Hạ boss tầng {self.state.run('tower', mode)['deep']} để mở tầng tiếp theo.")
        maze = data.MAZE_MAPS.index(cmd["map"]) + 1 if cmd["map"] in data.MAZE_MAPS else 0
        if maze and self.state.level < data.MAZE_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.MAZE_LEVEL} để vào Mê Cung.")
        if maze and maze != self._maze_pass and (maze not in data.MAZE_DOORS or maze > self.state.run("maze", mode)["deep"]):
            raise RuleError("Hôm nay bạn chưa tới tầng này.")
        night = cmd["map"] == data.MOUND_MAP
        if night and self.state.level < data.MOUND_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.MOUND_LEVEL} để vào Gò Ma.")
        verse = cmd["map"] == data.VERSE_MAP
        if verse and self.state.level < data.VERSE_LEVEL:
            raise RuleError(f"Cần đạt cấp {data.VERSE_LEVEL} để vào {data.VERSE_NAME}.")
        if cmd["map"] == data.MAZE_ROOM:
            raise RuleError(f"Kho báu nằm sau cổng đúng của tầng {len(data.MAZE)}.")
        if cmd["map"] in data.HUNT_MAPS:
            cost = data.STAMINA_COST[ground.cost if ground else "maze" if maze else cmd["map"] if night or verse else "tower"]
            self._need_stamina(cost)
            self.stats.consume_stamina(cost)
        self._maze_pass = 0
        if mode and (floor or maze or night or verse):
            self.state.modes["tower" if floor else "maze" if maze else cmd["map"]] = mode
        self.leave_fight()
        self.state.map_id, self._line, self._hunt = cmd["map"], None, None
        self.pk = self.pk and cmd["map"] in data.PK_MAPS
        if cmd["map"] == data.ARENA_MAP:                  # ai vào cũng là khán giả, ghi danh mới lên sàn
            return Result(True, "", {"hunt": self._start_hunt()})
        if cmd["map"] in data.PK_CALM:                    # khu yên bình: đang bật PK thì vào thế đánh nhau luôn
            return Result(True, "", {"hunt": self._start_hunt()} if self.pk else {})
        news = {"hunt": self._start_hunt(floor, maze=maze, night=night, verse=verse)} if cmd["map"] in data.HUNT_MAPS else {}
        if cmd["map"] in data.PRIVATE_MAPS and self.fight:
            self.social.summon(cmd["map"], self.fight.room.mode)
        return Result(True, "", news)

    def _channel(self, cmd) -> Result:
        channel, news = self._need_int(cmd["channel"], 1, data.CHANNEL_COUNT), {}
        moving = channel != self.state.channel and data.line_of(self.state.map_id, channel) and self._hunt is not None
        if moving and self.fight and (stay := max(self.fight.clash_at + data.PK_STAY, self.fight.heat) - self.fight.room.time) > 0:
            raise RuleError(f"Đang đánh nhau, {math.ceil(stay)} giây nữa mới đổi kênh được.")
        before, body = self._hunt, self._carry_pet(0) if moving else None
        self.state.channel = channel
        if moving:                                        # Bãi Tre: mỗi kênh một bầy quái; máu, Nội lực, thú cưng mang theo
            self.leave_fight()
            news = {"hunt": self._start_hunt(hp=before["hp"], qi=before["qi"], body=body)}
        return Result(True, f"Đã chuyển sang Kênh {channel}.", news)

    def _setting(self, cmd) -> Result:
        key, value = cmd["key"], cmd["value"]
        if key in ("volume", "music"):
            self.state.settings[key] = self._need_int(value, 0, 10)
        elif key in ("fullscreen", "show_names", "shortcuts") and isinstance(value, bool):
            self.state.settings[key] = value
        else:
            raise RuleError("Cài đặt không hợp lệ.")
        return Result(True)
