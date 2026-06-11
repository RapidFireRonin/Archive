import PySimpleGUI as sg

sg.theme('DarkBlue')

# Define the layout for the start screen
layout_start = [
    [sg.Text('Welcome to the Adventure Game!')],
    [sg.Text('You are standing in front of a castle. What do you do?')],
    [sg.Button('Enter the castle'), sg.Button('Walk away')]
]

# Define the layout for the castle screen
layout_castle = [
    [sg.Text('You enter the castle and find yourself in a dark hallway.')],
    [sg.Text('What do you do?')],
    [sg.Button('Keep walking down the hallway'), sg.Button('Turn back')]
]

# Define the layout for the throne room screen
layout_throne_room = [
    [sg.Text('You enter the throne room and find yourself facing the evil queen.')],
    [sg.Text('What do you do?')],
    [sg.Button('Fight the queen'), sg.Button('Surrender')]
]

# Define the layout for the victory screen
layout_victory = [
    [sg.Text('Congratulations, you have defeated the evil queen!')],
    [sg.Text('You have saved the kingdom and are hailed as a hero!')],
    [sg.Button('Play again'), sg.Button('Quit')]
]

# Define the layout for the defeat screen
layout_defeat = [
    [sg.Text('You have been defeated by the evil queen. Game over!')],
    [sg.Button('Play again'), sg.Button('Quit')]
]

# Create the main window and display the start screen
window = sg.Window('Adventure Game', layout_start)

# Game loop
while True:
    event, values = window.read()

    if event == sg.WIN_CLOSED:
        break

    if event == 'Enter the castle':
        # Hide the start screen and display the castle screen
        window.hide()
        window_castle = sg.Window('Adventure Game', layout_castle)

        # Wait for an event in the castle screen
        while True:
            event_castle, values_castle = window_castle.read()

            if event_castle == sg.WIN_CLOSED:
                break

            if event_castle == 'Keep walking down the hallway':
                # Hide the castle screen and display the throne room screen
                window_castle.hide()
                window_throne_room = sg.Window('Adventure Game', layout_throne_room)

                # Wait for an event in the throne room screen
                while True:
                    event_throne_room, values_throne_room = window_throne_room.read()

                    if event_throne_room == sg.WIN_CLOSED:
                        break

                    if event_throne_room == 'Fight the queen':
                        # Hide the throne room screen and display the victory screen
                        window_throne_room.hide()
                        window_victory = sg.Window('Adventure Game', layout_victory)

                        # Wait for an event in the victory screen
                        while True:
                            event_victory, values_victory = window_victory.read()

                            if event_victory == sg.WIN_CLOSED:
                                break

                            if event_victory == 'Play again':
                                # Close all windows and start a new game
                                window_victory.close()
                                window_castle.close()
                                window.un_hide()
                                break

                            if event_victory == 'Quit':
                                # Close all windows and exit the game
                                window_victory.close()
                                window_castle.close()
                                window.close()
                                break

                    if event_throne_room == 'Surrender':
                        # Hide the throne room screen and display the defeat screen
                        window_throne_room.hide()
                        window_defeat = sg.Window('AdventureGame', layout_defeat)

                    # Wait for an event in the defeat screen
                    while True:
                        event_defeat, values_defeat = window_defeat.read()

                        if event_defeat == sg.WIN_CLOSED:
                            break

                        if event_defeat == 'Play again':
                            # Close all windows and start a new game
                            window_defeat.close()
                            window_castle.close()
                            window.un_hide()
                            break

                        if event_defeat == 'Quit':
                            # Close all windows and exit the game
                            window_defeat.close()
                            window_castle.close()
                            window.close()
                            break

        if event_castle == 'Turn back':
            # Hide the castle screen and display the start screen
            window_castle.hide()
            window.un_hide()
            break

if event == 'Walk away':
    # Hide the start screen and display the defeat screen
    window.hide()
    window_defeat = sg.Window('Adventure Game', layout_defeat)

    # Wait for an event in the defeat screen
    while True:
        event_defeat, values_defeat = window_defeat.read()

        if event_defeat == sg.WIN_CLOSED:
            break

        if event_defeat == 'Play again':
            # Close all windows and start a new game
            window_defeat.close()
            window.un_hide()
            break

        if event_defeat == 'Quit':
            # Close all windows and exit the game
            window_defeat.close()
            window.close()
            break

window.close()