import fights
from .pot import Pot
from checkMetadata import CheckMetadata


class BossFight(Pot):
    # Insane Mode: what a boss in an ordinary room leaves (patches/bossfights.py). Kept as a pot's item (POT_BANK, by the number)
    def __init__(self, room, boss, index, dungeon):
        self.boss = boss
        super().__init__(room, 4, 4, index, dungeon, "boss")
        self.metadata = CheckMetadata("%s (room %03X)" % (fights.BOSSES[boss], room), self.metadata.area)

    @property
    def nameId(self):
        return "0x%03X-BOSS" % self.room

    def __repr__(self):
        return "Boss:%03x:%d" % (self.room, self.boss)
