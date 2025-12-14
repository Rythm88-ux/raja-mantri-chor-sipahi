# Raja Mantri Chor Sipahi – Web Game

This is a small multiplayer web version of the classic Raja‑Mantri‑Chor‑Sipahi game, built for a backend recruitment / college task. Four friends join a room, get random roles, and the Mantri has to guess who the Chor is. The backend handles rooms, roles, and scoring; the frontend is a simple HTML + JavaScript client on top.

---

## What this project does

- Lets a host create a room and share an 8‑character Room ID.
- Lets up to 4 players join the same room with their names.
- Randomly assigns roles (Raja, Mantri, Chor, Sipahi) from the backend.
- Shows each player their role in a popup as soon as the game starts.
- Gives the Mantri buttons to guess who the Chor is.
- Calculates points for the round and keeps a running scoreboard:
  - Raja: 1000  
  - Mantri: 800  
  - Sipahi: 500  
  - Chor: 0  
  - If Mantri guesses wrong, Chor steals Mantri’s 800 and Mantri drops to 0.
- Supports multiple rounds with cumulative scores.
- Shows a round result popup for everyone and a text‑based leaderboard.
- Shows final standings at the end of the game.

So it is basically the required backend plus a lightweight frontend you can open in the browser and play with four tabs instead of Postman.

---

## Tech stack

- Backend: Python + FastAPI (Uvicorn for running the server)
- Frontend: HTML, CSS, and vanilla JavaScript
- State: Stored in memory (a rooms dictionary with players, roles, scores, and round info)

There is no database, so it is easy to read, run, and reset.

---

## API overview

These are the main endpoints the frontend (or a tool like Postman) uses.

- POST `/room/create`  
  Create a new room, return `room_id` and the host’s `player_id`.

- POST `/room/join`  
  Join an existing room using the Room ID.

- GET `/room/players/{room_id}`  
  List players in the room (names and IDs, no roles).

- POST `/room/assign/{room_id}`  
  Host starts the round; backend shuffles and assigns roles.

- GET `/role/me/{room_id}/{player_id}`  
  Return only that player’s role.

- POST `/guess/{room_id}`  
  Mantri submits a guessed `player_id` as Chor.

- GET `/result/{room_id}`  
  Returns:
  - Current round and maximum rounds
  - Everyone’s role
  - `round_score` (this round)
  - `total_score` (cumulative)

- GET `/room/status/{room_id}`  
  Lightweight status used for polling from the client (phase, round, player count).

- POST `/room/next_round/{room_id}`  
  Host moves to the next round or finishes the game when the maximum rounds are done.

The backend keeps a `last_result_round` flag so scores from a round are added only once, even if `/result` is called multiple times.

---

## How to run it locally

1. Clone the repository:

git clone https://github.com/tvxsha/raja-mantri-chor-sipahi.git
cd raja-mantri-chor-sipahi
2. Create and activate a virtual environment:
python -m venv venv
venv\Scripts\activate # On Windows

or
source venv/bin/activate # On macOS / Linux


3. Install dependencies:
pip install -r requirements.txt


4. Start the backend:
uvicorn main:app --reload

The server will run at http://127.0.0.1:8000.
5. Open the frontend:
- Open index.html directly in a browser, or  
- Run `python -m http.server 5500` and open http://localhost:5500/index.html.

Open four tabs of the same page to simulate four players.

