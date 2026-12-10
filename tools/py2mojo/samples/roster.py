class Player:
    def __init__(self, name: str, score: int):
        self.name = name
        self.score = score
        self.wins = 0

    def win(self, pts: int):
        self.wins += 1
        self.score += pts

    def label(self) -> str:
        return f"{self.name}({self.score}/{self.wins})"


class League:
    def __init__(self, title: str):
        self.title = title
        self.players: list[Player] = []

    def join(self, name: str):
        self.players.append(Player(name, 0))

    def best(self) -> str:
        top = 0
        for i in range(len(self.players)):
            if self.players[i].score > self.players[top].score:
                top = i
        return self.players[top].name

    def award(self, name: str, pts: int):
        for i in range(len(self.players)):
            if self.players[i].name == name:
                self.players[i].win(pts)
                return
        raise KeyError("no player " + name)


team: list[Player] = []
team.append(Player("ann", 10))
team.append(Player("bob", 7))
team[1].win(5)
team[0].score -= 3
for p in team:
    print(p.label(), len(p.name))
total = 0
for i in range(len(team)):
    total += team[i].score
print("total", total, len(team))

lg = League("spring")
lg.join("cy")
lg.join("di")
lg.join("ed")
lg.award("di", 4)
lg.award("ed", 9)
lg.award("di", 6)
print(lg.title, lg.best(), lg.players[1].label(), len(lg.players))
try:
    lg.award("zz", 1)
except Exception as err:
    print("error:", err)
