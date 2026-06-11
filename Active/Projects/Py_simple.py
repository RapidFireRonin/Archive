import PySimpleGUI as sg

class AdventureGame:
    def __init__(self):
        self.game = { ... }
        self.current_state = 'start'

    def get_layout(self):
        return [
            [sg.Text('Choose Your Own Adventure', font=('Helvetica', 24), justification='center', size=(50, 1))],
            [sg.Text(self.game[self.current_state]['text'], font=('Helvetica', 16), justification='center', size=(50, 1), key='story')],
            [sg.Button(option, font=('Helvetica', 12), key=option) for option in self.game[self.current_state]['options']],
            [sg.Button('Quit', font=('Helvetica', 12))]
        ]

    def run(self):
        window = sg.Window('Adventure Game', self.get_layout(), font=('Helvetica', 12))
        while True:
            event, values = window.read()
            if event == sg.WIN_CLOSED or event == 'Quit':
                break
            elif event in ['Left', 'Right'] and self.current_state != 'start':
                self.current_state = self.game[self.current_state]['options'][0 if event == 'Left' else 1]
            elif event in self.game[self.current_state]['options']:
                self.current_state = event
            window['story'].update(self.game[self.current_state]['text'])
        window.close()

if __name__ == '__main__':
    game = AdventureGame()
    game.run()


