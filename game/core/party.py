"""Giao lưu giữa người chơi: xem thông tin của nhau, mời nhau vào tổ đội rồi cùng đi phó bản.

Ai cũng luôn có một tổ (`GameEngine.party`), lúc đầu chỉ có mình. Trận chung (arena.py) nhìn vào đó: cùng tổ thì vào chung một
trận ở mỗi phó bản và không đánh nhau được khi PK. Dân làng cũng mời được: họ do máy điều khiển (buddy.Buddy), nhận
lời ngay và theo người mời vào những khu đánh chung được (data.PARTY_MAPS). Không gặp dân làng nào vừa ý thì tự tạo một bot
(`party_bot`): chọn tên, dáng, vũ khí, tay nghề; từ đó bot được đối xử y như một dân làng.

Người khác được gọi bằng `who`: số mà World phát cho mỗi người khi vào làng, hoặc tên nếu là dân làng.
"""
from __future__ import annotations

import random

from . import data
from .buddy import Buddy, Kit, folk_state
from .errors import RuleError

ASKS = 5                                      # nhiều nhất mấy lời mời đang chờ một người trả lời


class Party:
    """Một tổ đội: người thật và dân làng đi theo họ. Người đứng đầu danh sách là tổ trưởng."""

    def __init__(self, engine):
        self.members = [engine]
        self.pals: dict[str, object] = {}     # tên dân làng hoặc bot -> engine của người đã mời
        self.kits: dict[str, Kit] = {}        # tên bot tự tạo -> bot đó ra sao

    @property
    def size(self) -> int:
        return len(self.members) + len(self.pals)

    def tell(self, text: str, but=None) -> None:
        for engine in self.members:
            if engine is not but:
                engine._emit("party", text=text)


class Social:
    """Phần giao lưu của một GameEngine."""

    def __init__(self, engine):
        self.engine = engine
        self.asks: dict[int, tuple] = {}      # số của người mời -> (hết hạn lúc nào, tổ của họ, engine của họ)
        self.asked_at = -1e9                  # lần cuối mình mời một người thật
        self.commands = {"player_info": self.info, "party_invite": self.invite, "party_bot": self.make, "party_answer": self.answer, "party_leave": self.leave, "party_kick": self.kick}

    # -------------------------------------------------- tìm người
    def _near(self, other) -> bool:
        """Có nhìn thấy nhau không: cùng một trận, hoặc cùng khu cùng kênh."""
        me = self.engine
        if me.fight or other.fight:
            return bool(me.fight and other.fight) and me.fight.room is other.fight.room
        return (me.state.map_id, me.state.channel) == (other.state.map_id, other.state.channel)

    def _find(self, who):
        """Engine của người này, hoặc tên nếu là dân làng. Chỉ thấy được người ở cạnh và người trong tổ."""
        me = self.engine
        if isinstance(who, str):
            if who in me.party.pals or who in data.folk_here(me.state.map_id, me.state.channel):
                return who
            raise RuleError("Người này không còn ở đây.")
        if isinstance(who, bool) or not isinstance(who, int):
            raise ValueError(who)
        other = me.world.find(who) if me.world else None
        if other is None or other is me or not (other.party is me.party or self._near(other)):
            raise RuleError("Người này không còn ở đây.")
        return other

    def _need_calm(self, engine, words: str) -> None:
        """Đang đánh nhau với người thì không đổi tổ, kẻo vào tổ để khỏi bị đánh, ra tổ để đánh lén."""
        if engine.fight and not engine.fight.room.bout and engine.fight.heated:
            raise RuleError(words)

    # -------------------------------------------------- lệnh
    def info(self, cmd):
        """Bảng thông tin của một người khác. Chỉ có những gì PlayerStats.card cho xem."""
        other = self._find(cmd["who"])
        if isinstance(other, str):
            from .engine import GameEngine                # engine nhập file này, nhập ở đầu file thì thành vòng
            kit = self.engine.party.kits.get(other, Kit(other, None, data.MODE))
            other = GameEngine(folk_state(other, self.engine.state.level, kit.weapon, kit.look), clock=self.engine.clock, rng=random.Random(0))
        return True, "", other.stats.card()

    def invite(self, cmd):
        me, other, now = self.engine, self._find(cmd["who"]), self.engine.clock()
        party = me.party
        name = other if isinstance(other, str) else other.state.name
        if name in party.pals or not isinstance(other, str) and other.party is party:
            raise RuleError(f"{name} đang ở trong tổ rồi.")
        if party.size >= data.PARTY_MAX:
            raise RuleError(f"Tổ đội đã đủ {data.PARTY_MAX} người.")
        if isinstance(other, str) or other.seat and other.seat.bot:
            if not isinstance(other, str) and other.pk:
                raise RuleError(f"{name} đang mải thách đấu, không đi cùng đâu.")
            party.pals[name] = me
            party.tell(f"{name} đã vào tổ đội.", me)
            self.muster()
            return True, f"{name} đã vào tổ đội!", {"joined": True}
        if len(other.party.members) > 1:
            raise RuleError(f"{name} đang ở tổ đội khác.")
        if 0 <= now - self.asked_at < data.PARTY_REST:
            raise RuleError("Từ từ, chờ vài giây rồi hãy mời tiếp.")
        asks = other.social.asks
        for key in [key for key, ask in asks.items() if ask[0] < now]:
            del asks[key]
        if me.tag not in asks:                            # đã mời mà người ta chưa trả lời thì thôi, không hỏi thêm lần nữa
            if len(asks) >= ASKS:
                raise RuleError(f"{name} đang có nhiều lời mời quá, lát nữa hãy mời.")
            asks[me.tag] = now + data.PARTY_ASK, party, me
            other._emit("party_ask", who=me.tag, name=me.state.name, level=me.state.level, left=data.PARTY_ASK)
        self.asked_at = now
        return True, f"Đã mời {name}, chờ người ta trả lời nhé.", {"joined": False}

    def make(self, cmd):
        """Tạo một bot đi cùng: cùng cấp với người tạo, mạnh yếu chỉ khác ở vũ khí và tay nghề."""
        me, party, name, kit = self.engine, self.engine.party, cmd["name"], Kit(cmd["look"], cmd["weapon"], cmd["skill"])
        if not all(isinstance(text, str) for text in (name, *kit)) or kit.look not in data.FOLK or kit.weapon not in data.BOT_ARMS or kit.skill not in data.BOT_SKILLS:
            raise RuleError("Bot này không tạo được.")
        name = " ".join(name.split())
        if not data.NAME_MIN <= len(name) <= data.NAME_MAX or not name.isprintable():
            raise RuleError(f"Tên phải dài {data.NAME_MIN}-{data.NAME_MAX} ký tự.")
        if party.size >= data.PARTY_MAX:
            raise RuleError(f"Tổ đội đã đủ {data.PARTY_MAX} người.")
        if name.casefold() in {other.casefold() for other in (*party.pals, *(engine.state.name for engine in party.members))}:
            raise RuleError(f"Trong tổ đã có người tên {name}.")
        party.pals[name], party.kits[name] = me, kit
        party.tell(f"Bot {name} đã vào tổ đội.", me)
        self.muster()
        return True, f"Bot {name} đã vào tổ đội!", {"joined": True}

    def answer(self, cmd):
        me, ask = self.engine, self.asks.pop(cmd["who"], None)
        if ask is None or ask[0] < me.clock():
            raise RuleError("Lời mời đã hết hạn.")
        _until, party, host = ask
        if cmd["yes"] is not True:
            host._emit("party", text=f"{me.state.name} chưa muốn vào tổ đội.")
            return True, "", {}
        if host.party is not party or host not in party.members:
            raise RuleError("Tổ đội này đã giải tán.")
        if len(me.party.members) > 1:
            raise RuleError("Bạn đang ở tổ đội khác, rời tổ trước đã.")
        if party.size >= data.PARTY_MAX:
            raise RuleError(f"Tổ đội đã đủ {data.PARTY_MAX} người.")
        self._need_calm(me, "Đang đánh nhau, xong rồi hãy vào tổ.")
        self._need_calm(host, f"{host.state.name} đang đánh nhau, lát nữa hãy vào tổ.")
        self.part()
        party.tell(f"{me.state.name} đã vào tổ đội.")
        party.members.append(me)
        me.party = party
        return True, f"Bạn đã vào tổ đội của {party.members[0].state.name}.", {}

    def leave(self, _cmd):
        if self.engine.party.size < 2:
            raise RuleError("Bạn chưa ở tổ đội nào.")
        self._need_calm(self.engine, "Đang đánh nhau, xong rồi hãy rời tổ.")
        self.part()
        return True, "Bạn đã rời tổ đội.", {}

    def kick(self, cmd):
        """Tổ trưởng cho ai ra cũng được, người khác thì chỉ cho dân làng do mình mời về."""
        me, who, party = self.engine, cmd["who"], self.engine.party
        lead = party.members[0] is me
        if isinstance(who, str):
            owner = party.pals.get(who)
            if owner is None:
                raise RuleError("Người này không ở trong tổ.")
            if owner is not me and not lead:
                raise RuleError("Chỉ tổ trưởng mới cho người khác ra khỏi tổ được.")
            owner.social.dismiss(who)
            party.tell(f"{who} đã rời tổ đội.", me)
            return True, f"{who} về làng rồi.", {}
        other = next((engine for engine in party.members if engine is not me and engine.tag == who), None)
        if other is None:
            raise RuleError("Người này không ở trong tổ.")
        if not lead:
            raise RuleError("Chỉ tổ trưởng mới cho người khác ra khỏi tổ được.")
        self._need_calm(other, f"{other.state.name} đang đánh nhau, lát nữa hãy cho ra.")
        other.social.part()
        other._emit("party", text="Tổ trưởng đã cho bạn ra khỏi tổ đội.")
        return True, f"{other.state.name} đã ra khỏi tổ đội.", {}

    # -------------------------------------------------- vào, ra
    def part(self) -> None:
        """Rời tổ đang ở, về lại tổ một mình. Dân làng do mình mời cũng về theo."""
        me, party = self.engine, self.engine.party
        for name in [name for name, owner in party.pals.items() if owner is me]:
            self.dismiss(name)
        me.party = Party(me)
        if me in party.members:
            party.members.remove(me)
            party.tell(f"{me.state.name} đã rời tổ đội.")

    def dismiss(self, name: str) -> None:
        """Cho một dân làng do mình mời về."""
        self.engine.party.pals.pop(name, None)
        self.engine.party.kits.pop(name, None)
        if seat := self.engine.fight:
            for bot in [bot for bot in seat.room.bots if bot.leader is seat and bot.name == name and bot.engine.party is self.engine.party]:
                bot.quit()

    def muster(self) -> None:
        """Vừa vào một khu đánh chung được: gọi dân làng trong tổ tới bên cạnh."""
        me = self.engine
        seat = me.fight
        if seat is None or seat.bot or seat.room.field.id not in data.PARTY_MAPS:
            return
        here = {who.engine.state.name for who in seat.room.players.values() if who.bot and who.engine.party is me.party}
        for name in [name for name, owner in me.party.pals.items() if owner is me and name not in here]:
            Buddy(seat, name, kit=me.party.kits.get(name))

    def summon(self, map_id: str, mode: str) -> None:
        """Mình vừa vào một phó bản: rủ những người trong tổ còn ở ngoài."""
        me = self.engine
        for other in me.party.members:
            if other is not me and not (other.fight and me.fight and other.fight.room is me.fight.room):
                other._emit("party_go", name=me.state.name, map=map_id, mode=mode, left=data.PARTY_ASK)

    # -------------------------------------------------- gửi về máy người chơi
    def view(self) -> dict:
        """Tổ đội lúc này. `part`: còn mấy phần máu, `map`: đang ở khu nào, `tag`: số của họ trong trận, 0 là dân làng còn ở nhà."""
        me, rows = self.engine, []
        for engine in me.party.members:
            state, hunt = engine.state, engine._hunt
            rows.append({"who": engine.tag, "tag": engine.tag, "name": state.name, "level": state.level, "look": {slot: item for slot, item in state.equipped.items() if slot != "pet"},
                         "part": max(0.0, hunt["hp"] / data.max_hp(state.level)) if hunt else 1.0, "map": state.map_id, "folk": False, "bot": "", "me": engine is me, "mine": False})
        for name, owner in me.party.pals.items():
            bot = next((bot for bot in owner.fight.room.bots if bot.name == name and bot.engine.party is me.party), None) if owner.fight else None
            hunt, kit = bot.engine._hunt if bot else None, me.party.kits.get(name)
            look = data.FOLK[kit.look] | {"weapon": kit.weapon} if kit else data.FOLK[name]
            rows.append({"who": name, "tag": bot.engine.tag if bot else 0, "name": name, "level": owner.state.level, "look": {slot: item for slot, item in look.items() if slot != "pet"},
                         "part": max(0.0, hunt["hp"] / data.max_hp(bot.engine.state.level)) if hunt else 1.0, "map": owner.state.map_id if bot else "", "folk": True, "bot": data.BOT_SKILLS[kit.skill][0].lower() if kit else "", "me": False, "mine": owner is me})
        return {"lead": me.party.members[0] is me, "head": me.party.members[0].tag, "rows": rows}