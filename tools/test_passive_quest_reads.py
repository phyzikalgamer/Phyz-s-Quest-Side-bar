"""Passive quest rendering must not change selection or open the quest log."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root.parent / 'Leveling Addon' / 'backups' / 'test-runtime'))
from lupa.lua51 import LuaRuntime

core = (root / 'PhyzQuestBar' / 'PhyzQuestBar.lua').read_text()
block = core[core.index('-- Passive rendering'):core.index('function QSB.FormatXP')]
for modern in (True, False):
    lua = LuaRuntime()
    lua.execute("""
QSB = {}
local selected = 2
function GetQuestLogSelection() return selected end
function SelectQuestLogEntry() error('Passive read changed quest selection') end
function GetQuestLogQuestText() return 'Description', 'Objectives' end
function GetQuestLogCompletionText() return 'Return to the quest giver' end
function GetQuestLogRewardXP() return 125 end
function UnitLevel() return 20 end
function GetTime() return 0 end
function wipe(t) for k in pairs(t) do t[k] = nil end end
function IsSecret() return false end
""")
    if modern:
        lua.execute("""
C_QuestLog = {
    GetSelectedQuest=function() return 202 end,
    SetSelectedQuest=function() error('Passive read changed quest selection') end,
}
""")
    lua.execute(block)
    lua.execute("""
local other = {questID=101,index=1,complete=true}
local current = {questID=202,index=2,complete=true}
assert(QSB.Details(other) == nil)
assert(QSB.TurnIn(other) == nil)
assert(QSB.Details(current) == 'Objectives')
assert(QSB.TurnIn(current) == 'Return to the quest giver')
assert(QSB.RewardXP(other) == 125)
-- A failed ID-based XP query must not select a quest for the fallback.
GetQuestLogRewardXP = function(id)
    if id then error('ID query unavailable') end
    return 250
end
assert(QSB.RewardXP({questID=303,index=3}) == nil)
assert(QSB.RewardXP(current) == 250)
-- A quest skipped earlier can be read once the player selects it.
if C_QuestLog then C_QuestLog.GetSelectedQuest=function() return 101 end
else GetQuestLogSelection=function() return 1 end end
assert(QSB.Details(other) == 'Objectives')
assert(QSB.TurnIn(other) == 'Return to the quest giver')
""")
print('PASS: modern and legacy passive reads never change selection; cached reads; deferred descriptions; safe XP fallback.')
