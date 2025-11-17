# 🐍 Hunt the Wumpus: Python Multiplayer Console Simulation

This project is a console-based simulation of the classic game "Hunt the Wumpus," implemented in Python using two separate files: `wumpus_server.py` (Game Logic) and `wumpus_client.py` (Interactive Player Interface).

It is designed to demonstrate core server logic before scaling up to a full client-server architecture (e.g., using Flask on a Raspberry Pi).

## ✨ Key Features & Code Specifics

### 1. Dynamic, Random Map Generation

The game map is not static (unlike the original 20-cave dodecahedron).

- **Dynamic Size:** The server generates a random number of caves (defaulting between 10 and 15 for easier console testing).
- **Connectivity:** The map is guaranteed to be a **connected graph**, ensuring all caves are reachable.
- **Wumpus Flavor:** Each cave is limited to a maximum of **three connections**, maintaining the feel of the original game's graph structure.

### 2. Multiplayer and Player Scent (Movement Perception)

The core game logic is adapted for competitive play:

- **Two-Player Interactive Mode:** The client runs an interactive loop alternating turns between **PLAYER_A** and **PLAYER_B**.
- **Player Movement Perception:** Other players in an adjacent cave emit a special "scent" or warning. This is represented by the **`MOVEMENT (Other player nearby)`** perception, allowing players to track each other.
- **Friendly Fire (PVP):** A player can shoot an arrow into an adjacent cave and potentially **kill another player** who might be hiding there. This adds a competitive layer to the hunting objective.

### 3. Hazard and Perception Logic

The server accurately models all hazards and their corresponding sensory clues:

| Hazard         | Adjacent Perception      | Immediate Encounter                                 |
| :------------- | :----------------------- | :-------------------------------------------------- |
| **Wumpus**     | `STENCH (Wumpus nearby)` | Game Over (Lost)                                    |
| **Pit**        | `BREEZE (Pit nearby)`    | Game Over (Lost)                                    |
| **Giant Bats** | `CHIRPING (Bats nearby)` | Teleport to random cave (then re-check for hazards) |

### 4. Game Flow and Win Condition

- **Turn Actions:** Players can choose to **Move (`M`)**, **Shoot (`S`)**, or **Pass (`P`)**.
- **Wumpus Behavior:** If a player misses the Wumpus with an arrow, the Wumpus has a **75% chance** of moving to an adjacent cave. If it moves into the shooter's cave, the shooter is eliminated.
- **Win Condition:** The game ends immediately when a player successfully shoots and kills the Wumpus (`wumpus_location` is set to `None` on the server).

## 🚀 How to Run

1.  Ensure you have both `wumpus_server.py` and `wumpus_client.py` in the same directory.
2.  Open your console or terminal inside the directory.
3.  Run the client file to start the interactive simulation:

    ```bash
    python wumpus_client.py
    ```

4.  Follow the prompts for **PLAYER_A** and **PLAYER_B** to take turns.
