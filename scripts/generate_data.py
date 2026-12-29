"""Generate reproducible synthetic PremierLeague data for the supplied DDL.
Run: python generate_data.py (writes data.sql alongside this script).
Only Python standard library is required.
"""
from pathlib import Path
from collections import defaultdict, Counter
from datetime import date, timedelta
import random

rng = random.Random(343)
rows = {t: [] for t in ('Stadium','Player','Manager','Referee','Season','Club','Membership','Tenure','ParticipatesIn','Match','Appearance')}
cols = {
'Stadium':'stadiumID,name,address,capacity',
'Player':'playerID,name,dateOfBirth,nationality,position',
'Manager':'managerID,name,dateOfBirth,nationality',
'Referee':'refereeID,name,dateOfBirth,nationality',
'Season':'seasonID,startDate,endDate',
'Club':'clubID,name,city,foundingYear,stadiumID',
'Membership':'membershipID,playerID,clubID,startDate,contractEndDate,weeklySalary,shirtNumber',
'Tenure':'tenureID,managerID,clubID,appointmentDate',
'ParticipatesIn':'clubID,seasonID',
'Match':'matchID,date,kickoffTime,attendance,refereeID,seasonID,stadiumID,homeClubID,homeGoals,homePossession,homeShots,homeShotsOnTarget,homeFouls,homeCorners,awayClubID,awayGoals,awayPossession,awayShots,awayShotsOnTarget,awayFouls,awayCorners',
'Appearance':'playerID,matchID,minutesPlayed,goals,assists,shots,passesAttempted,passesCompleted,yellowCards,redCards,isStarter'}
cities = ['London','Birmingham','Manchester','Liverpool','Leeds','Newcastle','Bristol','Sheffield','Nottingham','Leicester','Southampton','Brighton','Wolverhampton','Coventry','Derby','Norwich','Portsmouth','Reading','Sunderland','Oxford']
clubnames = ['Thames Rovers','Birmingham Albion','Irwell Athletic','Mersey City','Leeds Vale','Tyne United','Bristol Harbours','Sheffield Forge','Trent Forest','Leicester Town','Solent Athletic','Brighton Mariners','Wolverhampton Vale','Coventry Borough','Derby Riverside','Norwich Rangers','Portsmouth Dockers','Reading Royals','Wearside City','Oxford Wanderers']
first = ['Adam','Daniel','Lucas','Noah','James','Ethan','Oliver','Liam','Hugo','Leo','Samuel','Oscar','Mateo','Amir','Gabriel','Rafael','Victor','Alex','Felix','Isaac','Nicolas','Jonas','Max','David','Aaron']
last = ['Bennett','Miller','Clarke','Reed','Morgan','Walker','Hayes','Foster','Brooks','Parker','Dawson','Cole','Hughes','West','Green','Ross','Hart','Stone','Santos','Silva','Costa','Martin','Reyes','Khan','Patel','Chen','Tan','Wong','Garcia','Lopez','Keller','Meyer','Nolan','Young','Wright','King','Scott','Hill','Brown','Lewis']
nations = ['English','Scottish','Welsh','Irish','French','Spanish','Brazilian','Portuguese','German','Dutch','Belgian','Argentine','Italian','Danish','Norwegian','Swedish','Ghanaian','Nigerian','Japanese','Canadian']
for c, city in enumerate(cities,1):
    rows['Stadium'].append((c,clubnames[c-1]+' Ground',f'{100+c} League Road, {city}',rng.randrange(22000,65001,500)))
rows['Stadium'].append((21,'Thames New Arena','221 League Road, London',65000))
for c in range(1,21):
    rows['Club'].append((c,clubnames[c-1],cities[c-1],rng.randint(1880,1920),21 if c==1 else c))
positions=['Goalkeeper']*3+['Defender']*8+['Midfielder']*8+['Forward']*6
player_pos={}; roster={}
for c in range(1,21):
    roster[c]={}
    for slot,pos in enumerate(positions,1):
        p=(c-1)*25+slot
        player_pos[p]=pos; roster[c][slot]=p
        rows['Player'].append((p,first[(p-1)%25]+' '+last[(p-1)//25],date(rng.randint(1989,2003),rng.randint(1,12),rng.randint(1,28)),rng.choice(nations),pos))
for m in range(1,41):
    rows['Manager'].append((m,first[(m+7)%25]+' '+last[(m+20)%40],date(rng.randint(1960,1985),rng.randint(1,12),rng.randint(1,28)),rng.choice(nations)))
for r in range(1,26):
    rows['Referee'].append((r,first[(r+13)%25]+' '+last[(r+10)%40],date(rng.randint(1970,1990),rng.randint(1,12),rng.randint(1,28)),rng.choice(nations)))
seasons=[(1,date(2022,8,6),date(2023,5,28)),(2,date(2023,8,12),date(2024,5,19)),(3,date(2024,8,17),date(2025,5,25))]
rows['Season'].extend(seasons)
for c in range(1,21):
    rows['Tenure'].append((c,c,c,date(2022,7,1)))
    rows['Tenure'].append((20+c,20+c,c,date(2024,7,1)))
# Rotate one forward from each club in each summer; all other memberships remain continuous.
active={p:(c,slot,date(2022,7,1),rng.randrange(5000,100001,500)) for c,slots in roster.items() for slot,p in slots.items()}
rosters={}
def close(p,end):
    c,slot,start,salary=active[p]
    rows['Membership'].append((len(rows['Membership'])+1,p,c,start,end,salary,slot))
for sid,start,end in seasons:
    if sid>1:
        change=date(start.year,7,1)
        moving={c:roster[c][20] for c in roster}
        for c,p in moving.items():
            close(p,change-timedelta(days=1))
            newc=c%20+1
            roster[newc][20]=p
            active[p]=(newc,20,change,rng.randrange(5000,100001,500))
    rosters[sid]={c:dict(slots) for c,slots in roster.items()}
    rows['ParticipatesIn'].extend((c,sid) for c in range(1,21))
for p in sorted(active): close(p,date(2027,6,30))
# Circle method: 19 rounds followed by reverse fixtures. Dates spread across the season.
ring=list(range(1,21)); rounds=[]
for i in range(19):
    pairs=[]
    for j in range(10):
        a,b=ring[j],ring[-1-j]
        if (i+j)%2: a,b=b,a
        pairs.append((a,b))
    rounds.append(pairs)
    ring=[ring[0],ring[-1]]+ring[1:-1]
rounds += [[(b,a) for a,b in pairs] for pairs in rounds]

def team(c,sid,mid,goals_hint):
    slots=rosters[sid][c]
    # Leave two reserve slots unused, yielding players with no appearances for outer-join queries.
    groups={pos:[p for s,p in slots.items() if s not in (3,25) and player_pos[p]==pos] for pos in set(positions)}
    starters=[]
    for pos,n in [('Goalkeeper',1),('Defender',4),('Midfielder',4),('Forward',2)]:
        starters.extend(rng.sample(groups[pos],n))
    bench=[p for p in slots.values() if p not in starters and p not in (slots[3],slots[25]) and player_pos[p]!='Goalkeeper']
    subs=rng.sample(bench,3)
    replaced=rng.sample([p for p in starters if player_pos[p]!='Goalkeeper'],3)
    mins={p:90 for p in starters}
    for p,q in zip(replaced,subs):
        minute=rng.randint(55,82); mins[p]=minute; mins[q]=90-minute
    stats={}
    for p,m in mins.items():
        pos=player_pos[p]
        shot=rng.choices([0,1,2,3,4,5],[2,3,3,2,1,1])[0] if pos=='Forward' else rng.choices([0,1,2,3],[6,4,2,1])[0] if pos!='Goalkeeper' else 0
        if m<30: shot=min(shot,2)
        passes=max(1,round(m*rng.uniform(.23,.85)))
        complete=round(passes*rng.uniform(.68,.98))
        yellow=int(rng.random()<.12)
        stats[p]=[p,mid,m,0,0,shot,passes,complete,yellow,0,p in starters]
    # Allocate shots on target and goals to individual shooters; rare own goals omitted.
    shots=sum(a[5] for a in stats.values())
    target=sum(rng.random()<.40 for _ in range(shots))
    goals=min(goals_hint,target)
    available=[p for p,a in stats.items() for _ in range(a[5])]
    for p in rng.sample(available,goals):
        stats[p][3]+=1
        if rng.random()<.78:
            assister=rng.choice([q for q in mins if q!=p]); stats[assister][4]+=1
    rows['Appearance'].extend(tuple(a) for a in stats.values())
    return (goals,shots,target,rng.randint(5,18),rng.randint(0,11))
for sid,start,end in seasons:
    for rnd,pairs in enumerate(rounds):
        d=start+timedelta(days=round((end-start).days*rnd/37))
        for j,(h,a) in enumerate(pairs):
            mid=len(rows['Match'])+1
            stadium=21 if h==1 and sid==3 else h
            capacity=rows['Stadium'][stadium-1][3]
            hg,hs,ht,hf,hc=team(h,sid,mid,rng.choices([0,1,2,3,4,5],[16,28,28,18,8,2])[0])
            ag,ash,at,af,ac=team(a,sid,mid,rng.choices([0,1,2,3,4,5],[24,32,24,13,6,1])[0])
            poss=rng.randint(3300,6700)
            rows['Match'].append((mid,d,['12:30:00','15:00:00','17:30:00','20:00:00'][j%4],rng.randint(int(capacity*.65),capacity),(rnd*10+j+sid*7)%25+1,sid,stadium,h,hg,f'{poss/100:.2f}',hs,ht,hf,hc,a,ag,f'{(10000-poss)/100:.2f}',ash,at,af,ac))
# Validate all key constraints and cross-row assumptions from the domain.
assert len(rows['Match'])==1140 and len(rows['Appearance'])==31920
assert all(len({r[0] for r in rows[t]})==len(rows[t]) for t in rows if t not in ('Appearance','ParticipatesIn'))
assert len({r[:2] for r in rows['Appearance']})==len(rows['Appearance'])
assert len(set(rows['ParticipatesIn']))==60
mem=defaultdict(list)
for r in rows['Membership']: mem[r[1]].append(r)
for p,ms in mem.items():
    ms.sort(key=lambda r:r[3]); assert all(x[4]<y[3] for x,y in zip(ms,ms[1:]))
assert len(mem)==500
assert len(set(r[1] for r in rows['Tenure']))==40
assert set(r[2] for r in rows['Tenure'])==set(range(1,21))
by_match=defaultdict(list)
for r in rows['Appearance']:
    by_match[r[1]].append(r)
    assert 0<=r[2]<=90 and 0<=r[3]<=r[5] and 0<=r[7]<=r[6] and 0<=r[8]<=2 and 0<=r[9]<=1
for sid,start,end in seasons:
    fixtures=[r for r in rows['Match'] if r[5]==sid]
    assert len(fixtures)==380 and {(r[7],r[14]) for r in fixtures}=={(h,a) for h in range(1,21) for a in range(1,21) if h!=a}
    assert all(start<=r[1]<=end for r in fixtures)
    assert len({r[4] for r in fixtures})==25
    assert len([r for r in rows['ParticipatesIn'] if r[1]==sid])==20
    for m in fixtures:
        assert m[3]<=rows['Stadium'][m[6]-1][3]
        assert round(float(m[9])+float(m[16]),2)==100
        teams=defaultdict(list)
        for a in by_match[m[0]]:
            eligible=[r for r in mem[a[0]] if r[3]<=m[1]<=r[4]]
            assert len(eligible)==1 and eligible[0][2] in (m[7],m[14])
            teams[eligible[0][2]].append(a)
        for c,off in [(m[7],8),(m[14],15)]:
            aa=teams[c]; assert len(aa)==14 and sum(r[10] for r in aa)==11 and sum(r[2] for r in aa)==990
            assert sum(r[3] for r in aa)==m[off] and sum(r[5] for r in aa)==m[off+2] and m[off]<=m[off+3]<=m[off+2]
            assert sum(r[4] for r in aa)<=m[off]
# SQL literal quoting, batched INSERT statements, no external data files required.
def literal(v):
    if isinstance(v,bool): return 'TRUE' if v else 'FALSE'
    if isinstance(v,int): return str(v)
    if isinstance(v,date): return "'"+v.isoformat()+"'"
    return "'"+str(v).replace("'","''")+"'"
path=Path(__file__).with_name('data.sql')
with path.open('w',encoding='utf-8') as f:
    f.write('-- Synthetic Premier League sports analytics data (not actual league records).\n-- Three complete seasons, 2022/23 through 2024/25.\n-- Run once after schema.ddl; re-import schema.ddl before rerunning.\n-- Membership dates are inclusive; historical contract end dates are actual departure dates.\n-- All identifiers are supplied explicitly. Random seed: 343.\n-- Python validation checks completed before writing.\nSET search_path TO PremierLeague;\nBEGIN;\n\n')
    for t,rs in rows.items():
        f.write(f'-- {t}: {len(rs)} rows\n')
        for i in range(0,len(rs),500):
            f.write(f'INSERT INTO {t} ({cols[t]}) VALUES\n')
            f.write(',\n'.join('    ('+', '.join(map(literal,r))+')' for r in rs[i:i+500]))
            f.write(';\n\n')
    f.write('COMMIT;\n')
print('Validated synthetic rows:')
for t,rs in rows.items(): print(t,len(rs))
print(path, path.stat().st_size,'bytes')
