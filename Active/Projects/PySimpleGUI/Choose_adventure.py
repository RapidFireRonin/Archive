import PySimpleGUI as sg

# Define the GUI layout
layout = [
    [sg.Text('Choose Your Own Adventure', font=('Helvetica', 24), justification='center', size=(50, 1))],
    [sg.Text('Welcome to the Jungle', font=('Helvetica', 16), justification='center', size=(50, 1))],
    [sg.Multiline('You are on a jungle adventure. Do you go left or right?', size=(50, 4), font=('Helvetica', 12), key='story')],
    [sg.Button('Left', font=('Helvetica', 12)), sg.Button('Right', font=('Helvetica', 12)), sg.Button('Quit', font=('Helvetica', 12))]
]

# Create the GUI window
window = sg.Window('Choose Your Own Adventure Game', layout, size=(700, 400), font=('Helvetica', 12))

# Define the game logic
game = {
    'left': {
        'text': 'You see a tiger. Do you fight or run?',
        'options': ['Fight', 'Run']
    },
    'right': {
        'text': 'You see a river. Do you swim or follow the bank?',
        'options': ['Swim', 'Follow the bank']
    },
    'fight': {
        'text': 'You fight the tiger and win! You find a treasure chest. Do you open it or leave it?',
        'options': ['Open it', 'Leave it']
    },
    'run': {
        'text': 'You run away from the tiger and find a cave. Do you enter or keep running?',
        'options': ['Enter', 'Keep running']
    },
    'swim': {
        'text': 'You swim across the river and find a treasure chest. Do you open it or leave it?',
        'options': ['Open it', 'Leave it']
    },
    'follow the bank': {
        'text': 'You follow the bank of the river and find a boat. Do you take the boat or keep walking?',
        'options': ['Take the boat', 'Keep walking']
    },
    'enter': {
        'text': 'You enter the cave and find a treasure chest. Do you open it or leave it?',
        'options': ['Open it', 'Leave it']
    },
    'keep running': {
        'text': 'You keep running and find a village. Do you stay or keep running?',
        'options': ['Stay', 'Keep running']
    },
    'take the boat': {
        'text': 'You take the boat and find a treasure chest. Do you open it or leave it?',
        'options': ['Open it', 'Leave it']
    },
    'keep walking': {
        'text': 'You keep walking and find a village. Do you stay or keep walking?',
        'options': ['Stay', 'Keep walking']
    },
    'open it': {
        'text': 'You open the treasure chest and find a map. Do you follow the map or discard it?',
        'options': ['Follow the map', 'Discard it']
    },
    'leave it': {
        'text': 'You leave the treasure chest and continue your adventure.',
        'options': []
    },
    'follow the map': {
        'text': 'You follow the map and find a secret temple. Congratulations, you win!',
        'options': []
    },
    'discard it': {
        'text': 'You discard the map and continue your adventure.',
        'options': []
    }
}

