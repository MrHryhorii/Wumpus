import random
from typing import Dict, List, Set


class WumpusServer:
    def __init__(self, min_caves: int = 15, max_caves: int = 30):
        """Initialize server: choose number of caves, generate map, place hazards."""
        # Randomly determine the number of caves within the specified range
        self.num_caves = random.randint(min_caves, max_caves)
        print(f"Generating a cave system with {self.num_caves} nodes.")

        # Initialize game state
        self.caves: Dict[int, List[int]] = self._generate_map()
        self.game_state: Dict[str, Dict] = {}  # Stores player-specific data

        # Place the Wumpus and other hazards
        self._place_hazards()

    def _generate_map(self) -> Dict[int, List[int]]:
        """
        Create a random connected graph with a dynamic number of caves.
        Ensure each cave has between 1 and 3 connections for Wumpus flavor.
        """
        caves: Dict[int, Set[int]] = {i: set() for i in range(self.num_caves)}

        # 1. Ensure connectivity: simple chain to guarantee reachability
        for i in range(self.num_caves - 1):
            caves[i].add(i + 1)
            caves[i + 1].add(i)

        # 2. Add random connections until each node has up to 3 neighbors
        for i in range(self.num_caves):
            while len(caves[i]) < 3:
                possible = [
                    j
                    for j in range(self.num_caves)
                    if j != i and j not in caves[i] and len(caves[j]) < 3
                ]
                if not possible:
                    break  # no valid neighbors left for this node
                neighbor = random.choice(possible)
                caves[i].add(neighbor)
                caves[neighbor].add(i)

        # Convert sets to sorted lists for deterministic ordering when printed
        return {k: sorted(list(v)) for k, v in caves.items()}

    def _place_hazards(self) -> None:
        """
        Place the Wumpus, pits, and bats randomly on the generated map.
        Number of hazards scales with map size (min 2, approx 10%).
        """
        locations = list(range(self.num_caves))
        random.shuffle(locations)

        # Reserve positions: pop ensures uniqueness
        self.wumpus_location = locations.pop()

        num_pits = max(2, self.num_caves // 10)
        num_bats = max(2, self.num_caves // 10)

        # Assign pits and bats from remaining shuffled locations
        self.pits: Set[int] = set(locations[:num_pits])
        locations = locations[num_pits:]
        self.bats: Set[int] = set(locations[:num_bats])

    def get_map_data(self) -> Dict[int, List[int]]:
        """Return the cave structure for clients."""
        return self.caves

    def initialize_player(self, player_id: str) -> int:
        """Place a new player in a random, safe cave and return starting location."""
        safe_caves = [
            c
            for c in range(self.num_caves)
            if c != self.wumpus_location and c not in self.pits and c not in self.bats
        ]
        start_cave = random.choice(safe_caves) if safe_caves else 0
        self.game_state[player_id] = {"location": start_cave, "arrows": 5, "is_alive": True}
        return self.game_state[player_id]["location"]

    def _get_perceptions(self, cave_id: int) -> List[str]:
        """
        Determine what the player senses in adjacent caves, including other players.
        Returns a list of perception strings.
        """
        perceptions: List[str] = []
        neighbors = self.caves.get(cave_id, [])

        # Wumpus (Stench)
        if self.wumpus_location in neighbors:
            perceptions.append("STENCH (Wumpus nearby)")

        # Pits (Breeze)
        if any(pit in neighbors for pit in self.pits):
            perceptions.append("BREEZE (Pit nearby)")

        # Bats (Chirping)
        if any(bat in neighbors for bat in self.bats):
            perceptions.append("CHIRPING (Bats nearby)")

        # Other players nearby
        other_players = [
            pid
            for pid, state in self.game_state.items()
            if state["is_alive"] and state["location"] in neighbors and state["location"] != cave_id
        ]
        if other_players:
            perceptions.append("MOVEMENT (Other player nearby)")

        return perceptions

    def handle_player_turn(self, player_id: str, action: str, target_cave: int = None) -> Dict:
        """
        Process a player's turn: 'move', 'shoot', or 'pass'.
        Returns a result dict with status, message, and perceptions.
        """
        player = self.game_state.get(player_id)
        if not player or not player.get("is_alive"):
            return {"status": "lost", "message": "You are dead and cannot move.", "perceptions": []}

        current = player["location"]
        result = {
            "status": "ok",
            "message": f"Your current cave: {current}.",
            "perceptions": self._get_perceptions(current),
        }

        # --- Move ---
        if action == "move":
            if target_cave is None or target_cave not in self.caves[current]:
                return {"status": "error", "message": "Invalid move. Choose an adjacent cave.", "perceptions": self._get_perceptions(current)}
            # valid move
            player["location"] = target_cave
            result["message"] = f"You moved to cave {target_cave}."
            self._check_for_hazards(player_id, target_cave, result)

        # --- Shoot ---
        elif action == "shoot":
            if player["arrows"] <= 0:
                return {"status": "error", "message": "You have no arrows left!", "perceptions": self._get_perceptions(current)}
            if target_cave is None or target_cave not in self.caves[current]:
                return {"status": "error", "message": "Invalid target. You can only shoot into an adjacent cave.", "perceptions": self._get_perceptions(current)}

            player["arrows"] -= 1
            result["message"] = f"You shot into cave {target_cave}. Arrows remaining: {player['arrows']}."

            # Check for Wumpus hit
            if target_cave == self.wumpus_location:
                result["status"] = "win"
                result["message"] = "VICTORY! You killed the Wumpus!"
                self.wumpus_location = None  # Wumpus is dead!
            
            # Check for Friendly Fire (hitting another player)
            killed_player = False
            for pid, state in self.game_state.items():
                if pid != player_id and state["is_alive"] and state["location"] == target_cave:
                    state["is_alive"] = False
                    killed_player = True
                    result["message"] += f" You SHOT and KILLED player {pid}!"
                    
            if result["status"] != "win":
                # Wumpus move logic (only executes if Wumpus is still alive and wasn't shot)
                if self.wumpus_location is not None:
                    self._move_wumpus()
                    if self.wumpus_location == player["location"]:
                        player["is_alive"] = False
                        result["status"] = "lost"
                        result["message"] += " The Wumpus woke up and ate you!"

        # --- Pass ---
        elif action == "pass":
            result["message"] = "You passed your turn."

        else:
            return {"status": "error", "message": "Unknown action.", "perceptions": self._get_perceptions(current)}

        # Update perceptions based on the final location
        final_perceptions = self._get_perceptions(self.game_state[player_id]["location"])
        result["perceptions"] = final_perceptions
        return result

    def _check_for_hazards(self, player_id: str, new_location: int, result: Dict) -> None:
        """Check immediate hazards for a player entering a new cave. Mutates result and player state."""
        player = self.game_state[player_id]

        # Pit
        if new_location in self.pits:
            result["status"] = "lost"
            result["message"] += " You fell into a pit! Game over."
            player["is_alive"] = False
            return

        # Wumpus
        if new_location == self.wumpus_location:
            result["status"] = "lost"
            result["message"] += " You stumbled upon the Wumpus! Game over."
            player["is_alive"] = False
            return

        # Bats: teleport player to a random cave and re-check hazards
        if new_location in self.bats:
            new_cave = random.randrange(self.num_caves)
            player["location"] = new_cave
            result["message"] += f" Giant bats picked you up and dropped you in cave {new_cave}."
            # Recursively check hazards at the new location
            self._check_for_hazards(player_id, new_cave, result)
            return

    def _move_wumpus(self) -> None:
        """Wumpus moves with a 75% chance to a neighboring cave after a missed shot."""
        if random.random() >= 0.75:
            return  # 25% chance to stay
        neighbors = self.caves.get(self.wumpus_location, [])
        if not neighbors:
            return  # no neighbors to move to
        # choose a neighbor safely
        self.wumpus_location = random.choice(neighbors)
