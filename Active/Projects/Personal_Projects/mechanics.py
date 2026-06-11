import random
import pickle

def save_game(self):
    with open('game_state.pkl', 'wb') as f:
        pickle.dump(self, f)
    self.output_callback("Game saved successfully.")

def load_game(self):
    try:
        with open('game_state.pkl', 'rb') as f:
            state = pickle.load(f)
            self.__dict__.update(state.__dict__)
            self.output_callback("Game loaded successfully.")
    except FileNotFoundError:
        self.output_callback("No saved game found.")


class Quest:
    def __init__(self, name, description, required, reward):
        self.name = name
        self.description = description
        self.required = required
        self.reward = reward
        self.completed = False

    def check_completion(self, player_actions):
        if all(action in player_actions for action in self.required):
            self.complete_quest()

    def complete_quest(self):
        self.completed = True
        self.player.inventory.append(self.reward)
        self.output_callback(f"Quest '{self.name}' completed! Reward: {self.reward}")




class Game:
    def __init__(self, output_callback):
        
        self.quests = [Quest("First Blood", "Defeat your first enemy.", ["fight"], "sword of might")]
        self.player = Player()
        self.world = World()
        self.output_callback = output_callback
        self.is_running = True
        self.state = "awaiting_name"

    def generate_enemy(self):
        # Example enemy generation based on current location
        if self.player.location == "forest":
            enemy = {'name': 'Forest Troll', 'health': 30, 'strength': 5, 'defense': 2}
        elif self.player.location == "cave":
            enemy = {'name': 'Cave Bat', 'health': 20, 'strength': 3, 'defense': 1}
        else:
            enemy = {'name': 'Wild Dog', 'health': 15, 'strength': 2, 'defense': 1}
        return enemy

    def start(self):
        self.output_callback("Welcome to the adventure!")
        self.output_callback("Enter your character's name:")

    def process_input(self, input_text):
        if self.state == "awaiting_name":
            self.player.name = input_text
            self.player.setup_character()
            self.output_callback(f"Welcome, {self.player.name}!")
            self.state = "playing"
            self.describe_current_location()
        elif self.state == "playing":  # Ensure commands are processed only in the playing state
            self.handle_command(input_text)


    def describe_current_location(self):
        current_location = self.world.get_location(self.player.location)
        self.output_callback(f"You are at {current_location.name}")
        self.output_callback(current_location.description)
        self.show_options(current_location)

    def show_options(self, location):
        options = "\n".join([f"{idx + 1}. {action}" for idx, action in enumerate(location.actions)])
        self.output_callback(f"Options:\n{options}")

    def handle_command(self, input_text):
        try:
            action_index = int(input_text) - 1
            current_location = self.world.get_location(self.player.location)
            if 0 <= action_index < len(current_location.actions):
                action_method_name = current_location.actions[action_index]
                action_method = getattr(self, action_method_name, None)
                if action_method:
                    action_method()
                else:
                    self.output_callback(f"No such action: {action_method_name}")
            else:
                self.output_callback("Invalid action number, please choose again.")
        except ValueError:
            self.output_callback("Invalid input, please enter a number.")

    def explore(self):
        # Dynamic exploration outcomes
        if random.choice([True, False]):
            found_item = random.choice(["herb", "potion", "rusty sword"])
            self.player.inventory.append(found_item)
            self.output_callback(f"While exploring, you found a {found_item}.")
        else:
            self.output_callback("You explore the area but find nothing of interest.")

    def talk(self):
        self.output_callback("You talk to a local villager who gives you some useful advice.")

    def fight(self):
        enemy = self.generate_enemy()  # Assume a method to create or fetch an enemy based on location
        while self.player.health > 0 and enemy['health'] > 0:
            player_attack = max(0, self.player.strength + random.randint(-5, 5) - enemy['defense'])
            enemy_attack = max(0, enemy['strength'] + random.randint(-5, 5) - 5)  # Assume player defense is a constant 5
            enemy['health'] -= player_attack
            self.player.health -= enemy_attack
            self.output_callback(f"You dealt {player_attack} damage and received {enemy_attack} damage.")
            if enemy['health'] <= 0:
                self.output_callback("You defeated the enemy!")
                self.player.gain_experience(10)  # Assume a method to increase player experience
            if self.player.health <= 0:
                self.output_callback("You have been defeated. Game over.")
                self.quit_game()

    def quit_game(self):
        self.output_callback("Exiting game.")
        self.is_running = False

class Player:
    def __init__(self):
        self.name = ""
        self.location = "start"
        self.health = 100
        self.strength = 10
        self.intelligence = 10
        self.charisma = 10
        self.inventory = []
        self.equipment = {}

    def setup_character(self):
        self.inventory.append("starter kit")
        # Future enhancements could include character class choices, affecting attributes.


class World:
    def __init__(self):
        self.locations = {
            "start": Location("Starting Village", "A peaceful village with friendly locals.", ["explore", "talk", "fight", "quit_game"]),
            "forest": Location("Enchanted Forest", "Full of mystical creatures and hidden secrets.", ["explore", "fight", "gather"]),
            "cave": Location("Dark Cave", "Rumored to hold vast treasures but filled with dangers.", ["explore", "fight", "search"])
        }

    def get_location(self, location_id):
        return self.locations.get(location_id, None)


class Location:
    def __init__(self, name, description, actions):
        self.name = name
        self.description = description
        self.actions = actions
