# CORNERED: rules (as built in the video simulation)

This is the reference the game must match. Every number here comes from `video/sim6.py`. If you change a rule, change it there too, or note here which side is ahead.

## World

- Map: 5200 x 3000 units. Simulation runs at 60 steps per second.
- The hero is born at (1250, 1780). It is reborn at the same spot after a death.
- There are 3 regions (`region(x,y)`, with wavy borders):
  - **Green Plains**: centre and west, the start.
  - **Ancient Forest**: east of x ≈ 3150.
  - **Rocky Mountains**: north of y ≈ 760.
- **Fog of war**: a 200-unit grid, revealed by detection range.
- **The world grows stronger**: every 150 s of world time (at most 3 times), every living normal enemy gets +1 level: HP x1.17, damage x1.16.
- **Chests**: 6 in the plains (tier 1) and 7 in the forest (tier 2). They drop gear.

## Enemies

Normal enemies scale with level: HP x1.17^(lv-1), damage x1.16^(lv-1), size +5% per level. Bosses don't scale.

| Kind | Where | Lv | HP | Dmg | Atk/s | Armor | XP | Attack |
|---|---|---|---|---|---|---|---|---|
| Triangle | plains | 1-3 | 40 | 5.6 | .64 | 0 | 25 | lunge |
| Circle | plains | 2-3 | 34 | 6 | .60 | 0 | 35 | long lunge |
| Hexagon | mountains | 5-7 | 90 | 12 | .45 | 3 | 70 | ground slam |
| Spitter | forest | 8-12 | 62 | 6 | .40 | 1 | 62 | ranged shot, poison |
| Swarm (groups of 5) | forest | 8-11 | 20 | 3 | .50 | 0 | 16 | quick lunge |

Bosses, one of each:

| Boss | Lv | HP | Dmg | Armor | XP | Drop |
|---|---|---|---|---|---|---|
| Scarred Triangle | 5 | 360 | 15 | 1.5 | 230 | Scarred Fang (+10 dmg) |
| Thorn Guardian | 8 | 1250 | 27 | 5 | 650 | Thorn Heart (+9 armor, +90 HP) |
| Forest Stalker | 10 | 950 | 24 | 3 | 520 | Venom Fang (+16 dmg) |
| The Giant | 12 | 5800 | 72 | 6 | 3000 | the end |

- **The Giant**: at 66% and 36% HP it roars, throws the hero back and calls small enemies. In the final fight it is raised to Lv 13 (`RAGE`).
- **Packs**: when the hero attacks an enemy of Lv 3 or higher, its neighbours within 230 units join in.
- **Aggro and leash**: each kind has an aggro range and a leash distance (see `KIND` in `sim6.py`).

## Hero

Level-up XP needed, from Lv 1 to Lv 14: 100, 125, 150, 200, 250, 325, 400, 500, 650, 800, 1000, 1200, 1500, 1800. Max level is 14.

Each level gives +1 to one attribute (all start at 1):

| Attribute | Gives |
|---|---|
| **STR** | max HP 50 + 10/pt, damage 5 + 1/pt, HP regen 1 + .2/pt, body size |
| **AGI** | attacks/s .8 x (1 + 5%/pt), armor .25/pt, move speed +1%/pt |
| **INT** | mana 20 + 10/pt, mana regen .5 + .3/pt, cooldowns x 1/(1 + 4.5%/pt) |
| **PER** | crit chance 2%/pt (max 60%, crit = x2), detection range 340 x (1 + 3%/pt) |

- **Armor**: damage taken x 22/(22 + armor). Armor reduces damage by a share, never to zero.
- **Damage dealt**: (damage x crit) x random .85-1.15, minus the target's armor, at least 1.
- **Dodge** (a skill from the start): one sidestep out of an attack it sees coming, with a 6 s cooldown x INT factor. It isn't used on tiny hits unless HP is below 30%.
- **Skills**: one random new skill at Lv 5, and another after evolving.

| Skill | Mana | Cooldown | Effect |
|---|---|---|---|
| Power Strike | 15 | 6 s | 250% damage |
| Whirlwind | 20 | 7 s | hits all around |
| Heal | 20 | 14 s | restores 30% HP |
| Fireball | 18 | 5 s | explodes on impact |

- **Evolution at Lv 10**: the class comes from the most-picked attribute. STR gives Warrior, AGI gives Blade Dancer, INT gives Mage, PER gives Hunter. Evolving gives max HP x1.35, damage x1.3, attack speed x1.1, a bigger body and a full heal.
- **Gear**: four slots (weapon, armor, boots, ring) in three tiers (common, uncommon, rare).
  - Weapons: +3 / +6 / +13 damage
  - Armor: +1.5 / +3 / +6
  - Boots: +12 / +20 / +30% speed
  - Rings: +20 / +45 / +100 HP
- **Death**: the hero is reborn at its birthplace and **keeps its levels, attributes and skills but loses all gear**.

## How the square decides (the autopilot)

This is what makes the video unscripted, and it becomes the game's auto mode.

- **States**: birth, explore, fight, flee, rest, loot.
- **Fight or not**: it estimates time-to-kill against time-to-die, counting the whole nearby pack (`ratio`).
  - It starts a fight when the ratio is above .7 (1.05 for bosses).
  - It only fights bosses at 85% HP or more.
  - It ignores enemies 4+ levels below it.
- **Flee**: it runs when it is losing. That means HP below a limit and slower to kill than to die, or outnumbered, or the fight was a bad call. It runs away from all threats it can see.
- **Memory**: an enemy it fled from at above 60% HP is avoided for 15 s.
- **Rest**: it rests at a rock to regen when HP is below 55%. It explores again above 62%.
- **Attribute pick**: random, but weighted.
  - Base weights: STR 1, AGI 1, INT .75, PER .75, plus .5 per earlier pick of the same attribute.
  - Nearly died (HP < 30%) since the last level: STR +.7.
  - Fled more than twice since the last level: AGI +.5.
