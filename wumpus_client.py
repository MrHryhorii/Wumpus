import itertools
from typing import Dict, List, Optional

from wumpus_server import WumpusServer


class WumpusClient:
    def __init__(self, player_id: str, server_instance: WumpusServer):
        """Client that interacts with a WumpusServer instance (simulation mode)."""
        self.id: str = player_id
        self.server: WumpusServer = server_instance
        self.location: Optional[int] = None
        self.map_data: Dict[int, List[int]] = {}
        self.current_perceptions: List[str] = []
        self.is_alive: bool = True

    def connect(self) -> None:
        """Simulate receiving the map and initial position from the server."""
        print(f"[{self.id}] Connecting to the server...")
        self.map_data = self.server.get_map_data()
        self.location = self.server.initialize_player(self.id)
        print(f"[{self.id}] Map received. Starting cave: {self.location}")
        self.update_state_pass()

    def show_info(self) -> None:
        """Display current information to the player (console)."""
        if not self.is_alive:
            print(f"\n--- {self.id} STATUS ---")
            print(f"[{self.id}] YOU ARE DEAD.")
            return

        print(f"\n--- {self.id} INFO ---")
        print(f"Current cave: {self.location}")
        arrows = self.server.game_state.get(self.id, {}).get("arrows", 0)
        print(f"Arrows left: {arrows}")
        neighbors = self.map_data.get(self.location, [])
        print(f"Neighboring caves (possible destinations): {neighbors}")
        perceptions = ", ".join(self.current_perceptions) or "Nothing unusual"
        print(f"Perceptions: {perceptions}")

    def update_state_pass(self) -> None:
        """Send a pass action to the server to update perceptions/state."""
        result = self.server.handle_player_turn(self.id, "pass")
        self._process_server_result(result)

    def move(self, target_cave: int) -> None:
        """Request a move to target_cave."""
        print(f"[{self.id}] Trying to move to cave {target_cave}...")
        result = self.server.handle_player_turn(self.id, "move", target_cave)
        self._process_server_result(result)

    def shoot(self, target_cave: int) -> None:
        """Request to shoot into target_cave."""
        print(f"[{self.id}] Trying to shoot into cave {target_cave}...")
        result = self.server.handle_player_turn(self.id, "shoot", target_cave)
        self._process_server_result(result)

    def _process_server_result(self, result: Dict) -> None:
        """Handle server response: update local view and print messages."""
        print(f"[{self.id}] Server message: {result.get('message', '')}")
        # Update perceptions
        self.current_perceptions = result.get("perceptions", [])

        # Defensive: ensure we have a server-side state for this player
        player_state = self.server.game_state.get(self.id)
        if player_state:
            self.location = player_state.get("location", self.location)
            self.is_alive = player_state.get("is_alive", self.is_alive)
        else:
            # If server has no record, mark as dead/inactive
            self.is_alive = False

        status = result.get("status")
        if status == "lost" and not self.is_alive:
            print(f"[{self.id}] --- GAME OVER: DEFEAT ---")
        elif status == "win":
            print(f"[{self.id}] --- GAME OVER: VICTORY ---")

    def handle_interactive_turn(self) -> bool:
        """
        Handle one interactive turn for the client.
        Returns True if action completed (move/shoot/pass or player dead), False to retry.
        """
        if not self.is_alive:
            print(f"[{self.id}] You are dead and cannot act.")
            return True  # pass turn

        self.show_info()

        neighbors = self.map_data.get(self.location, [])
        if not neighbors:
            print(f"[{self.id}] No neighboring caves to move to.")
            return True

        print("\nChoose action:")
        print(" [M] - Move")
        print(" [S] - Shoot")
        print(" [P] - Pass")

        action = input(f"[{self.id}] Your action (M/S/P): ").strip().upper()

        if action == "P":
            self.update_state_pass()
            return True

        if action == "M":
            try:
                target = int(
                    input(f"[{self.id}] Where to move? (Enter cave number from {neighbors}): ")
                )
                if target not in neighbors:
                    print("Invalid move. Choose an adjacent cave.")
                    return False
                self.move(target)
            except ValueError:
                print("Invalid format. Try again.")
                return False

        elif action == "S":
            arrows = self.server.game_state.get(self.id, {}).get("arrows", 0)
            if arrows <= 0:
                print("You have no arrows!")
                return False
            try:
                target = int(
                    input(f"[{self.id}] Where to shoot? (Enter cave number from {neighbors}): ")
                )
                if target not in neighbors:
                    print("Invalid target. You can only shoot into an adjacent cave.")
                    return False
                self.shoot(target)
            except ValueError:
                print("Invalid format. Try again.")
                return False

        else:
            print("Unknown action. Use M, S or P.")
            return False

        return True


def game_loop():
    """Interactive game loop for two players (console)."""
    # 1. Start the server (creates the map)
    server = WumpusServer(min_caves=10, max_caves=15)

    # 2. Initialize clients
    client_a = WumpusClient("PLAYER_A", server)
    client_b = WumpusClient("PLAYER_B", server)

    client_a.connect()
    client_b.connect()

    players = [client_a, client_b]

    print("\n" + "=" * 50)
    print("INTERACTIVE 'HUNT THE WUMPUS' GAME")
    print(f"The map contains {server.num_caves} caves.")
    print("To win, find and kill the Wumpus with an arrow.")
    print("=" * 50)

    turn_iterator = itertools.cycle(players)
    game_over = False

    while not game_over:
        current_player = next(turn_iterator)

        # If any player already won (server state), end the game
        any_win = any(
            server.game_state.get(p.id, {}).get("is_alive") is False and
            # detect explicit win by checking last message isn't robust server-side;
            # better: check a server-managed 'game_over' flag or scan last statuses.
            False
            for p in players
        )
        # we don't rely on the above heuristic. Instead, check server state for Wumpus death:
        # Simplest approach: if someone has 'status' win last turn, they were printed already.
        # For safety, continue until all players dead or someone explicitly wins via server responses.

        # Present current player's turn
        print(f"\n>>>> TURN: {current_player.id} <<<<")

        turn_completed = False
        while not turn_completed:
            turn_completed = current_player.handle_interactive_turn()

        # If someone killed the Wumpus, server would have set that player's last result to 'win'
        # We can determine victory by checking if any player's arrows/shots produced win earlier (server prints it).
        # For robust control, inspect server state for a 'wumpus_alive' attribute if available.
        wumpus_alive = True
        # attempt to detect wumpus presence: if any player got 'win' message it was displayed; here we do a safe probe:
        # We rely on server internals minimally: check server.wumpus_location attribute exists and remains int.
        # (If server implemented a flag, prefer that.)
        if getattr(server, "wumpus_location", None) is None:
            wumpus_alive = False

        # End conditions
        if not wumpus_alive:
            game_over = True
            print("\n--- GAME OVER: SOMEONE WON! ---")
            break

        if not players[0].is_alive and not players[1].is_alive:
            game_over = True
            print("\n--- GAME OVER: ALL PLAYERS DEAD ---")
            break


if __name__ == "__main__":
    game_loop()
