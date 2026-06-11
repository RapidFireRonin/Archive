import PySimpleGUI as sg
import json

class AdventureGame:
    def __init__(self):
        # Load game dictionary from JSON file
        with open('Dictionary.json', 'r') as f:
            self.game = json.load(f)
        self.current_state = 'start'
        self.inventory = []

    def get_layout(self):
        inventory_layout = [[sg.Text('Inventory:', font=('Helvetica', 16))]] + \
                           [[sg.Text(item, font=('Helvetica', 12))] for item in self.inventory]

        return [
            [sg.Text('Choose Your Own Adventure', font=('Helvetica', 24), justification='center', size=(50, 1))],
            [sg.Text(self.game[self.current_state]['text'], font=('Helvetica', 16), justification='center', size=(50, 1), key='story')],
            [sg.Button(option, font=('Helvetica', 12), key=option) for option in self.game[self.current_state]['options']],
            [sg.Column(inventory_layout, size=(300, 200), scrollable=True)],
            [sg.Button('Save Game', font=('Helvetica', 12)), sg.Button('Load Game', font=('Helvetica', 12)), sg.Button('Quit', font=('Helvetica', 12))]
        ]

    def run(self):
        window = sg.Window('Adventure Game', self.get_layout(), font=('Helvetica', 12))
        while True:
            event, values = window.read()
            if event == sg.WIN_CLOSED or event == 'Quit':
                break
            elif event == 'Save Game':
                self.save_game()
            elif event == 'Load Game':
                self.load_game()
            elif event in ['Left', 'Right'] and self.current_state != 'start':
                self.current_state = self.game[self.current_state]['options'][0 if event == 'Left' else 1]
            elif event in self.game[self.current_state]['options']:
                self.current_state = event
                if 'inventory' in self.game[self.current_state]:
                    self.inventory.extend(self.game[self.current_state]['inventory'])
            window['story'].update(self.game[self.current_state]['text'])
            window['Inventory:'].update('Inventory: ' + ', '.join(self.inventory))
        window.close()

    def save_game(self):
        with open('savegame.json', 'w') as f:
            json.dump({'current_state': self.current_state, 'inventory': self.inventory}, f)

    def load_game(self):
        with open('savegame.json', 'r') as f:
            data = json.load(f)
            self.current_state = data['current_state']
            self.inventory = data['inventory']

if __name__ == '__main__':
    game = AdventureGame()
    game.run()


