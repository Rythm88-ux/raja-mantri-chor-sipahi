from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uuid
import random

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rooms = {}


class CreateRoomRequest(BaseModel):
    player_name: str
    max_rounds: int


class JoinRoomRequest(BaseModel):
    room_id: str
    player_name: str


class GuessRequest(BaseModel):
    guessed_player_id: str


@app.get("/")
def read_root():
    return {"status": "ok"}


@app.post("/room/create")
def create_room(data: CreateRoomRequest):
    room_id = str(uuid.uuid4())[:8]
    player_id = str(uuid.uuid4())[:8]

    rooms[room_id] = {
        "players": [{"player_id": player_id, "name": data.player_name}],
        "roles_assigned": False,
        "roles": {},
        "scores": {},              # cumulative across rounds
        "guess": None,
        "game_started": False,
        "round": 1,
        "max_rounds": data.max_rounds,
        "phase": "lobby",
        "last_result_round": None,  # to avoid double-scoring
    }

    return {
        "room_id": room_id,
        "player_id": player_id,
        "player_name": data.player_name,
    }


@app.post("/room/join")
def join_room(data: JoinRoomRequest):
    room_id = data.room_id

    if room_id not in rooms:
        return {"error": "Room not found"}

    if len(rooms[room_id]["players"]) >= 4:
        return {"error": "Room is full"}

    player_id = str(uuid.uuid4())[:8]
    new_player = {"player_id": player_id, "name": data.player_name}
    rooms[room_id]["players"].append(new_player)

    return {
        "room_id": room_id,
        "player_id": player_id,
        "player_name": data.player_name,
        "total_players": len(rooms[room_id]["players"]),
    }


@app.post("/room/assign/{room_id}")
def assign_roles(room_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]
    players = room["players"]

    if len(players) != 4:
        return {"error": "Need exactly 4 players to assign roles"}

    roles_list = ["Raja", "Mantri", "Chor", "Sipahi"]
    random.shuffle(roles_list)

    room["roles"] = {}
    for i, player in enumerate(players):
        role = roles_list[i]
        player_id = player["player_id"]
        room["roles"][player_id] = role

    room["roles_assigned"] = True
    room["game_started"] = True
    room["guess"] = None
    room["phase"] = "role_view"
    room["last_result_round"] = None  # reset for this round

    return {
        "room_id": room_id,
        "message": "Roles assigned successfully",
        "players": [
            {"player_id": p["player_id"], "name": p["name"]}
            for p in players
        ],
    }


@app.get("/role/me/{room_id}/{player_id}")
def get_my_role(room_id: str, player_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]

    if not room["roles_assigned"]:
        return {"error": "Roles not assigned yet"}

    roles = room["roles"]

    if player_id not in roles:
        return {"error": "Player not found in this room"}

    my_role = roles[player_id]

    return {
        "room_id": room_id,
        "player_id": player_id,
        "role": my_role,
    }


@app.post("/guess/{room_id}")
def make_guess(room_id: str, data: GuessRequest):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]

    if not room["roles_assigned"]:
        return {"error": "Roles not assigned yet"}

    roles = room["roles"]
    guessed_player_id = data.guessed_player_id

    if guessed_player_id not in roles:
        return {"error": "Guessed player not in this room"}

    room["guess"] = guessed_player_id
    return {"room_id": room_id, "message": "Guess recorded"}


@app.get("/room/status/{room_id}")
def room_status(room_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}
    room = rooms[room_id]
    return {
        "room_id": room_id,
        "roles_assigned": room.get("roles_assigned", False),
        "game_started": room.get("game_started", False),
        "phase": room.get("phase", "lobby"),
        "round": room.get("round", 1),
        "max_rounds": room.get("max_rounds", 1),
        "player_count": len(room["players"]),
    }


@app.get("/result/{room_id}")
def get_result(room_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]

    if not room["roles_assigned"]:
        return {"error": "Roles not assigned yet"}

    if room["guess"] is None:
        return {"error": "No guess made yet"}

    roles = room["roles"]
    players = room["players"]
    guess_id = room["guess"]

    points = {"Raja": 1000, "Mantri": 800, "Sipahi": 500, "Chor": 0}

    # find real Chor
    real_chor_id = None
    for pid, role in roles.items():
        if role == "Chor":
            real_chor_id = pid
            break

    # base scores by role
    round_scores = {pid: points[role] for pid, role in roles.items()}

    # adjust if Mantri guessed wrong
    if guess_id != real_chor_id:
        for pid, role in roles.items():
            if role == "Chor":
                round_scores[pid] += points["Mantri"]
            if role == "Mantri":
                round_scores[pid] = 0

    current_round = room.get("round", 1)
    last_result_round = room.get("last_result_round")
    cumulative = room.get("scores", {})

    # add scores only once per round
    if last_result_round != current_round:
        for pid, score in round_scores.items():
            cumulative[pid] = cumulative.get(pid, 0) + score
        room["scores"] = cumulative
        room["last_result_round"] = current_round

    room["phase"] = "result"

    return {
        "room_id": room_id,
        "round": current_round,
        "max_rounds": room.get("max_rounds", 1),
        "players": [
            {
                "player_id": p["player_id"],
                "name": p["name"],
                "role": roles[p["player_id"]],
                "round_score": round_scores[p["player_id"]],
                "total_score": cumulative.get(p["player_id"], 0),
            }
            for p in players
        ],
    }


@app.get("/room/players/{room_id}")
def list_players(room_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]
    return {
        "room_id": room_id,
        "players": room["players"],
    }


@app.post("/room/next_round/{room_id}")
def next_round(room_id: str):
    if room_id not in rooms:
        return {"error": "Room not found"}

    room = rooms[room_id]

    if len(room["players"]) != 4:
        return {"error": "Need exactly 4 players"}

    current = room.get("round", 1)
    max_rounds = room.get("max_rounds", 1)

    if current >= max_rounds:
        room["phase"] = "finished"
        return {
            "room_id": room_id,
            "round": current,
            "max_rounds": max_rounds,
            "message": "Game finished",
            "phase": room["phase"],
        }

    # move to next round, keep cumulative scores
    room["round"] = current + 1
    room["roles_assigned"] = False
    room["roles"] = {}
    room["guess"] = None
    room["game_started"] = False
    room["phase"] = "lobby"
    room["last_result_round"] = None

    return {
        "room_id": room_id,
        "round": room["round"],
        "max_rounds": max_rounds,
        "message": "Ready for next round",
        "phase": room["phase"],
    }
