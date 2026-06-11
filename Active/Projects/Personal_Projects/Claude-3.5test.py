import time
import sys

def typewrite(text):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(0.03)
    print()

def get_choice(options):
    while True:
        choice = input("Enter your choice (A/B/C): ").upper()
        if choice in options:
            return choice
        print("Invalid choice. Please try again.")

def game_over(ending):
    typewrite("\n" + ending)
    typewrite("\nGame Over. Thanks for playing!")
    sys.exit()

def main():
    typewrite("The Hunt for Gollum: Aragorn's Quest\n")
    typewrite("You are Aragorn, son of Arathorn, heir of Isildur. The year is 3017 of the Third Age, and Gandalf the Grey has tasked you with a perilous mission: to find and capture the creature Gollum. The fate of Middle-earth may depend on the success of your quest.\n")

    # Question 1
    typewrite("\n1. Where do you begin your search?")
    typewrite("A) The Gladden Fields")
    typewrite("B) Mirkwood")
    typewrite("C) The Misty Mountains")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYou journey to the Gladden Fields, where Isildur fell and lost the One Ring. The marshy terrain is treacherous, but you find traces of a small, agile creature.")
        
        # Question 2
        typewrite("\n2. How do you proceed?")
        typewrite("A) Follow the tracks into the marshes")
        typewrite("B) Seek information from local Stoor Hobbits")
        typewrite("C) Set up camp and observe for a few days")
        choice = get_choice(['A', 'B', 'C'])

        if choice == 'A':
            typewrite("\nYou follow the tracks into the marshes but lose the trail. Your quest ends in failure.")
            game_over("Ending: Lost in the Marshes")
        elif choice == 'B':
            typewrite("\nThe Stoor Hobbits provide valuable information, leading you to Mirkwood.")
        else:
            typewrite("\nAfter observing for days, you determine Gollum has moved on to Mirkwood.")

    elif choice == 'B':
        typewrite("\nYou enter the dark and perilous forest of Mirkwood, knowing Gollum once dwelled here.")
    else:
        typewrite("\nYou begin your search in the Misty Mountains, where Gollum first found the Ring.")
        typewrite("\nAfter a fruitless search, you receive word that Gollum was spotted near Mirkwood.")

    # Question 3
    typewrite("\n3. Which path do you take in Mirkwood?")
    typewrite("A) The Elven Road")
    typewrite("B) The Old Forest Road")
    typewrite("C) Venture off the known paths")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nOn the Elven Road, you encounter a group of Wood-elves.")
        
        # Question 4
        typewrite("\n4. How do you interact with the Wood-elves?")
        typewrite("A) Ask for their help in tracking Gollum")
        typewrite("B) Conceal your true purpose and pass through quietly")
        typewrite("C) Share your mission and seek counsel from their king, Thranduil")
        choice = get_choice(['A', 'B', 'C'])

        if choice == 'A':
            typewrite("\nThe Wood-elves agree to aid you. Their keen senses and knowledge of the forest prove invaluable.")
        elif choice == 'B':
            typewrite("\nYou pass through quietly but miss out on valuable assistance.")
        else:
            typewrite("\nThranduil provides counsel and sends a small group of elves to assist you.")

    elif choice == 'B':
        typewrite("\nOn the Old Forest Road, you find clear signs of Gollum's passage.")
    else:
        typewrite("\nVenturing off known paths, you stumble upon Gollum's hideout.")

    # Question 5
    typewrite("\n5. You find signs of Gollum. What's your next move?")
    typewrite("A) Set a trap using food as bait")
    typewrite("B) Continue tracking him stealthily")
    typewrite("C) Try to communicate with him from a distance")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYour trap works, but Gollum is more clever than anticipated.")
    elif choice == 'B':
        typewrite("\nYour stealth pays off as you follow Gollum to the edge of Mirkwood.")
    else:
        typewrite("\nYour attempt to communicate spooks Gollum, but you manage to keep on his trail.")

    # Question 6
    typewrite("\n6. Gollum is preparing to cross a river. What do you do?")
    typewrite("A) Attempt to capture him before he crosses")
    typewrite("B) Let him cross and continue following")
    typewrite("C) Try to cut him off downstream")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYou spring into action, but Gollum is surprisingly agile. A fierce struggle ensues.")
        
        # Question 7
        typewrite("\n7. How do you approach the capture?")
        typewrite("A) Use your superior strength to subdue him")
        typewrite("B) Try to reason with him and offer help")
        typewrite("C) Use elven rope to bind him quickly")
        choice = get_choice(['A', 'B', 'C'])

        if choice == 'A':
            typewrite("\nYour strength prevails, but Gollum is injured in the struggle.")
        elif choice == 'B':
            typewrite("\nGollum seems to calm down, but it's a ruse. He attacks suddenly!")
        else:
            typewrite("\nYou successfully bind Gollum with the elven rope, but he shrieks and wails, attracting unwanted attention.")

    elif choice == 'B':
        typewrite("\nYou follow Gollum across the river, but lose valuable time.")
    else:
        typewrite("\nYour attempt to cut him off is successful, and you confront Gollum.")

    # Question 8
    typewrite("\n8. A group of Easterlings approaches, drawn by the commotion. What's your next move?")
    typewrite("A) Hide and wait for them to pass")
    typewrite("B) Fight them off")
    typewrite("C) Pretend to be a simple traveler with a sick companion")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYou successfully hide, but the delay allows Gollum to escape.")
        game_over("Ending: The Elusive Quarry")
    elif choice == 'B':
        typewrite("\nYou engage the Easterlings in combat. It's a tough battle, but you emerge victorious.")
    else:
        typewrite("\nYour deception works, but the Easterlings' suspicion makes your journey more difficult.")

    # Question 9
    typewrite("\n9. With Gollum captured, what's your next course of action?")
    typewrite("A) Head directly to Mirkwood to imprison Gollum")
    typewrite("B) Make for Rivendell to seek Lord Elrond's counsel")
    typewrite("C) Journey to Lothlórien to consult Lady Galadriel")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYou imprison Gollum in Mirkwood, but he eventually escapes.")
        game_over("Ending: The Mirkwood Imprisonment")
    elif choice == 'B':
        typewrite("\nYou decide to bring Gollum to Rivendell. The journey is long and arduous.")
    else:
        typewrite("\nYour journey to Lothlórien is perilous, but Lady Galadriel's wisdom proves invaluable.")

    # Question 10
    typewrite("\n10. As you near your destination, you're ambushed by orcs seeking to free Gollum. How do you react?")
    typewrite("A) Stand and fight, protecting Gollum at all costs")
    typewrite("B) Release Gollum temporarily to better defend yourself")
    typewrite("C) Use Gollum as a distraction to escape")
    choice = get_choice(['A', 'B', 'C'])

    if choice == 'A':
        typewrite("\nYou battle fiercely, determined to complete your mission. Your skill and determination prevail, and you defeat the orcs.")
        game_over("Ending: The Vigilant Guardian")
    elif choice == 'B':
        typewrite("\nGollum escapes during the chaos, but you survive the ambush.")
        game_over("Ending: The Twist of Fate")
    else:
        typewrite("\nYour plan works, but Gollum is lost in the process. The information he held is now beyond reach.")
        game_over("Ending: The Pyrrhic Victory")

if __name__ == "__main__":
    main()