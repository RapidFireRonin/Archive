from story_config import TELLS

STORY = {
    "start": {
        "text": "THE SKY CHANGED YESTERDAY. \n\nNot the color, but the feeling. A heaviness. A static charge that makes your hair stand on end. \n\nThey say it's a solar storm. You know better. People are acting... wrong. \n\nChoose your path.",
        "image": "assets/star_bg.png",
        "choices": [
            {"text": "ELENA (The Journalist) - Chasing the truth.", "next": "elena_intro", "effect": {"character": "JOURNALIST"}},
            {"text": "JACK (The Worker) - Digging too deep.", "next": "jack_intro", "effect": {"character": "WORKER"}},
            {"text": "DR. ARIS (The Doctor) - Seeing the symptoms.", "next": "aris_intro", "effect": {"character": "DOCTOR"}}
        ]
    },
    
    # --- ELENA'S PATH ---
    "elena_intro": {
        "text": "You are Elena. Your editor killed the story about the 'lights' over the power plant. Said it was mass hysteria. \n\nYou're at the cafe meeting a source. He sounds terrified on the phone. The cafe is unusually quiet. The barista is staring at the wall.",
        "image": "assets/bg_cafe.png",
        "choices": [
            {"text": "WAIT FOR HALLOWAY", "next": "elena_meet_source", "effect": {}},
            {"text": "CHECK THE ALLEY", "next": "elena_alley", "effect": {"suspicion": 10}}
        ]
    },
    "elena_meet_source": {
        "text": "Your source, Mr. Halloway, sits down. He's sweating profusely, despite the AC being on full blast. He drinks water frantically. \n\n'They aren't people, Elena. I saw my wife... she unhinged her jaw to eat... something.'",
        "image": "assets/bg_cafe.png", # Reusing cafe bg
        "choices": [
            {"text": "INTERROGATE HIM", "next": "interrogate_halloway", "effect": {}},
            {"text": "CALM HIM DOWN", "next": "halloway_calm", "effect": {}}
        ]
    },
    "halloway_calm": {
        "text": "You try to calm him down, but he grabs your arm. His grip is like iron. 'Don't trust anyone who doesn't blink,' he whispers. \n\nSuddenly, the barista screams. Halloway bolts.",
        "image": "assets/bg_cafe.png",
        "choices": [
            {"text": "CHASE HIM", "next": "elena_alley", "effect": {"suspicion": 5}},
            {"text": "STAY PUT", "next": "elena_stay", "effect": {}}
        ]
    },
    "elena_stay": {
        "text": "You stay. The barista looks at you. Her eyes are... wrong. You realize you need to leave. Now.",
        "image": "assets/bg_cafe.png",
        "choices": [
            {"text": "GO TO SUBWAY", "next": "subway_hub", "effect": {}}
        ]
    },
    "elena_alley": {
        "text": "You check the alley. Shadows move. You see a figure standing perfectly still, facing the brick wall. It's Halloway. \n\nHe turns. His eyes are entirely black for a split second before returning to normal.",
        "image": "assets/bg_cafe.png", # Placeholder
        "choices": [
            {"text": "CONFRONT HIM", "next": "interrogate_halloway", "effect": {"suspicion": 20}},
            {"text": "RUN", "next": "elena_escape", "effect": {}}
        ]
    },
    "elena_escape": {
        "text": "You run until your lungs burn. You find yourself at the subway entrance. It's the only place underground. Safe? Maybe.",
        "image": "assets/bg_cafe.png", # Placeholder
        "choices": [
            {"text": "ENTER SUBWAY", "next": "subway_hub", "effect": {}}
        ]
    },
    "interrogate_halloway": {
        "type": "interrogation",
        "target": "Halloway",
        "is_alien": False, # He is actually human, just scared
        "text": "Halloway is shaking. You need to know if he's one of THEM or just crazy. \n\n(Type your questions in the chat box on the right)",
        "image": "assets/bg_cafe.png", # Placeholder
        "next_success": "halloway_safe", # If you correctly identify him as human
        "next_fail": "halloway_doomed"   # If you think he's alien
    },
    "halloway_safe": {
        "text": "You realize he's human. Terrified, but human. You take his evidence—a flash drive. \n\n'Go to the subway,' he whispers. 'It's safe there.'",
        "image": "assets/bg_cafe.png",
        "choices": [
            {"text": "GO TO SUBWAY", "next": "subway_hub", "effect": {"evidence": 1}}
        ]
    },
    "halloway_doomed": {
        "text": "You pull away, convinced he's one of them. He screams as 'police' officers drag him into a van. You are alone.",
        "image": "assets/bg_cafe.png",
        "choices": [
            {"text": "GO TO SUBWAY", "next": "subway_hub", "effect": {"guilt": 10}}
        ]
    },

    # --- JACK'S PATH ---
    "jack_intro": {
        "text": "You are Jack. The jackhammer vibrates in your bones. You broke through into a cavern that wasn't on the blueprints. \n\nIt smells like ozone and... cinnamon? The air is thick.",
        "image": "assets/bg_office.png", # Placeholder
        "choices": [
            {"text": "ENTER CAVERN", "next": "jack_cavern", "effect": {}},
            {"text": "CALL FOREMAN", "next": "jack_foreman", "effect": {}}
        ]
    },
    "jack_foreman": {
        "text": "You call Mike, the foreman. He answers immediately. 'Don't go in there, Jack. Stay where you are.' \n\nHis voice sounds... synthesized.",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "IGNORE HIM", "next": "jack_cavern", "effect": {"suspicion": 10}},
            {"text": "WAIT", "next": "jack_wait", "effect": {}}
        ]
    },
    "jack_wait": {
        "text": "You wait. Mike arrives. He's smiling too wide. 'Good job, Jack. Come look at this.'",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "INTERROGATE MIKE", "next": "interrogate_mike", "effect": {}}
        ]
    },
    "jack_cavern": {
        "text": "The walls are lined with organic resin. You see pods. One is open. \n\nYour foreman, Mike, is standing there. He's staring at the pod. He doesn't seem to notice you.",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "HEY MIKE!", "next": "interrogate_mike", "effect": {}},
            {"text": "SNEAK CLOSER", "next": "mike_weird", "effect": {}}
        ]
    },
    "mike_weird": {
        "text": "You sneak closer. Mike is humming a sound that makes your teeth ache. He touches the resin lovingly.",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "CONFRONT HIM", "next": "interrogate_mike", "effect": {"suspicion": 20}}
        ]
    },
    "interrogate_mike": {
        "type": "interrogation",
        "target": "Mike",
        "is_alien": True, # Mike is an impostor
        "text": "Mike turns slowly. He smiles, but it doesn't reach his eyes. \n\n(Type your questions in the chat box on the right)",
        "image": "assets/bg_office.png",
        "next_success": "mike_fight", # Identified as alien
        "next_fail": "mike_trap"     # Trusted him
    },
    "mike_fight": {
        "text": "You see the glitch in his movement. You swing your shovel before he can lunge. He bleeds blue. You run.",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "GO TO SUBWAY", "next": "subway_hub", "effect": {"knowledge": 1}}
        ]
    },
    "mike_trap": {
        "text": "You trust Mike. He leads you deeper. 'It's beautiful, isn't it Jack?' he says. You feel a sting in your neck. \n\nYou wake up later, groggy.",
        "image": "assets/bg_office.png",
        "choices": [
            {"text": "STUMBLE TO SUBWAY", "next": "subway_hub", "effect": {"infected": True}}
        ]
    },

    # --- DR. ARIS'S PATH ---
    "aris_intro": {
        "text": "You are Dr. Aris. The ER is overflowing. Patients with no pulse but who are walking and talking. \n\nA nurse, Sarah, hands you a chart. 'Bed 4 is asking for brains,' she jokes. But she isn't laughing.",
        "image": "assets/bg_home.png", # Placeholder
        "choices": [
            {"text": "CHECK BED 4", "next": "aris_patient", "effect": {}},
            {"text": "TALK TO SARAH", "next": "interrogate_sarah", "effect": {}}
        ]
    },
    "aris_patient": {
        "text": "Bed 4 is empty. The restraints are torn. You hear a noise behind the curtain.",
        "image": "assets/bg_home.png",
        "choices": [
            {"text": "OPEN CURTAIN", "next": "aris_attack", "effect": {}},
            {"text": "CALL SECURITY", "next": "aris_security", "effect": {}}
        ]
    },
    "aris_attack": {
        "text": "A patient lunges at you! Sarah tackles him with inhuman strength. She looks at you, panting. 'Run, Doctor!'",
        "image": "assets/bg_home.png",
        "choices": [
            {"text": "IS SHE HUMAN?", "next": "interrogate_sarah", "effect": {}}
        ]
    },
    "aris_security": {
        "text": "Security doesn't answer. The hospital is silent. Sarah is standing at the nurses' station, staring at a blank monitor.",
        "image": "assets/bg_home.png",
        "choices": [
            {"text": "APPROACH SARAH", "next": "interrogate_sarah", "effect": {}}
        ]
    },
    "interrogate_sarah": {
        "type": "interrogation",
        "target": "Sarah",
        "is_alien": True, # Sarah is an impostor
        "text": "Sarah is tapping her pen. The rhythm is... mathematical. Prime numbers. \n\n(Type your questions in the chat box on the right)",
        "image": "assets/char_sarah.png",
        "next_success": "sarah_reveal",
        "next_fail": "sarah_deceive"
    },
    "sarah_reveal": {
        "text": "You ask her about her kids. She forgets their names. She hisses and leaps out the window. \n\nThe hospital is compromised.",
        "image": "assets/bg_home.png",
        "choices": [
            {"text": "GO TO SUBWAY", "next": "subway_hub", "effect": {"knowledge": 1}}
        ]
    },
    "sarah_deceive": {
        "text": "You trust her. She hands you a 'sedative'. You inject it. The world goes dark.",
        "image": "assets/bg_home.png",
        "choices": [
            {"text": "WAKE UP IN SUBWAY", "next": "subway_hub", "effect": {"infected": True}}
        ]
    },

    # --- CONVERGENCE ---
    "subway_hub": {
        "text": "The subway station is a makeshift shelter. You meet the others. \n\nElena, Jack, and Dr. Aris (or whoever survived). \n\nBut someone here is lying. The lights flicker.",
        "image": "assets/bg_office.png", # Placeholder
        "choices": [
            {"text": "TALK TO SURVIVORS", "next": "final_interrogation", "effect": {}}
        ]
    },
    "final_interrogation": {
        "text": "A stranger in a military coat approaches. 'I can get one of you out,' he says. 'But only the human.' \n\nHe looks at you. Then he looks at your companion.",
        "image": "assets/bg_office.png", # Placeholder
        "choices": [
            {"text": "I AM HUMAN", "next": "finale_judge", "effect": {}},
            {"text": "HE IS THE ALIEN!", "next": "finale_accuse", "effect": {}}
        ]
    },
    "finale_judge": {
        "text": "The stranger scans you. Green light. 'Clear.' \n\nHe turns to the others. He raises his weapon. \n\nDid you make the right choices? Did you bring an infected friend with you?",
        "image": "assets/hud_overlay.png",
        "choices": [
            {"text": "END GAME", "next": "start", "effect": {}}
        ]
    },
    "finale_accuse": {
        "text": "You accuse the other survivor. The soldier scans them. \n\nRED LIGHT. \n\nYou were right. They were infected. You are saved.",
        "image": "assets/hud_overlay.png",
        "choices": [
            {"text": "END GAME", "next": "start", "effect": {}}
        ]
    }
}
