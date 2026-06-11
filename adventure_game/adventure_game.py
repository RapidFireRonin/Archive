rint("\n=== MYSTERY MANSION ADVENTURE ===")
    print("You stand before a dark mansion on a stormy night.")
    print("\n1. Enter through the front door")
    print("2. Go around to the back")
    print("3. Leave and go home")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        front_door()
    elif choice == "2":
        back_door()
    elif choice == "3":
        go_home()
    else:
        print("Invalid choice!")
        start_game()

def front_door():
    print("\nYou push open the creaky front door.")
    print("A grand hallway stretches before you with a staircase.")
    print("\n1. Go upstairs")
    print("2. Check the room on the left")
    print("3. Check the room on the right")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        upstairs()
    elif choice == "2":
        left_room()
    elif choice == "3":
        right_room()
    else:
        print("Invalid choice!")
        front_door()

def back_door():
    print("\nYou find a locked back door and a broken window.")
    print("\n1. Try to break the lock")
    print("2. Climb through the window")
    print("3. Go back to the front")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        print("\nThe lock won't budge. You hurt your hand!")
        back_door()
    elif choice == "2":
        print("\nYou climb through and find yourself in the kitchen.")
        kitchen()
    elif choice == "3":
        start_game()
    else:
        print("Invalid choice!")
        back_door()

def upstairs():
    print("\nYou climb the stairs. They creak loudly.")
    print("You find a bedroom with a treasure chest!")
    print("\n1. Open the chest")
    print("2. Look under the bed")
    print("3. Go back downstairs")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        print("\n*** YOU WIN! ***")
        print("The chest contains gold and jewels!")
        play_again()
    elif choice == "2":
        print("\nA monster grabs you! GAME OVER!")
        play_again()
    elif choice == "3":
        front_door()
    else:
        print("Invalid choice!")
        upstairs()

def left_room():
    print("\nYou enter a dusty library.")
    print("A book on the shelf glows mysteriously.")
    print("\n1. Read the glowing book")
    print("2. Search the desk")
    print("3. Leave the room")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        print("\nThe book reveals a secret passage upstairs!")
        upstairs()
    elif choice == "2":
        print("\nYou find a key! It might be useful.")
        front_door()
    elif choice == "3":
        front_door()
    else:
        print("Invalid choice!")
        left_room()

def right_room():
    print("\nYou enter a dark dining room.")
    print("A chandelier hangs precariously above.")
    print("\n1. Walk under the chandelier")
    print("2. Go around the edge of the room")
    print("3. Leave the room")
    
    choice = input("\nWhat do you do? (1-3): ")
    
    if choice == "1":
        print("\nThe chandelier falls! GAME OVER!")
        play_again()
    elif choice == "2":
        print("\nYou find a door leading to the kitchen.")
        kitchen()
    elif choice == "3":
        front_door()
    else:
        print("Invalid choice!")
        right_room()

def kitchen():
    print("\nYou're in an old kitchen.")
    print("There's a pantry and a door to the hallway.")
    print("\n1. Check the pantry")
    print("2. Go to the hallway")
    
    choice = input("\nWhat do you do? (1-2): ")
    
    if choice == "1":
        print("\nYou find food and a flashlight!")
        kitchen()
    elif choice == "2":
        front_door()
    else:
        print("Invalid choice!")
        kitchen()

def go_home():
    print("\nYou decide to leave. Sometimes discretion is the better part of valor.")
    print("GAME OVER - You survived but found no treasure!")
    play_again()

def play_again():
    choice = input("\nPlay again? (y/n): ")
    if choice.lower() == 'y':
        start_game()
    else:
        print("\nThanks for playing!")

if __name__ == "__main__":
    start_game()