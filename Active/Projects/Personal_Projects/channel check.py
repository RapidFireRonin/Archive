import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import dash_bootstrap_components as dbc

# Initialize the Dash app
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Star Wars: Underworld Adventure"

# Define the adventure stages and choices
adventure = {
    'start': {
        'text': "Anakin and Obi-Wan are sent on a mission to Coruscant's underworld. What do they do first?",
        'choices': {
            'explore': "Explore the dark alleys.",
            'contact': "Contact local informants.",
            'ambush': "Set up an ambush for potential threats.",
            'meditate': "Meditate to sense the surroundings."
        },
        'next': {
            'explore': 'stage_1_explore',
            'contact': 'stage_1_contact',
            'ambush': 'stage_1_ambush',
            'meditate': 'stage_1_meditate'
        }
    },
    'stage_1_explore': {
        'text': "They explore the dark alleys and encounter a group of thugs. What do they do?",
        'choices': {
            'fight': "Engage in a fight.",
            'negotiate': "Try to negotiate.",
            'flee': "Flee the scene.",
            'capture': "Capture one for interrogation."
        },
        'next': {
            'fight': 'stage_2_fight',
            'negotiate': 'stage_2_negotiate',
            'flee': 'stage_2_flee',
            'capture': 'stage_2_capture'
        }
    },
    'stage_1_contact': {
        'text': "They contact a local informant who offers crucial information. What's their next move?",
        'choices': {
            'bribe': "Bribe the informant for more details.",
            'trust': "Trust the informant and follow the lead.",
            'double_cross': "Double-cross the informant.",
            'interrogate': "Interrogate the informant for more info."
        },
        'next': {
            'bribe': 'stage_2_bribe',
            'trust': 'stage_2_trust',
            'double_cross': 'stage_2_double_cross',
            'interrogate': 'stage_2_interrogate'
        }
    },
    'stage_1_ambush': {
        'text': "They set up an ambush and capture a suspicious character. What's next?",
        'choices': {
            'interrogate': "Interrogate the character.",
            'release': "Release the character.",
            'follow': "Follow the character.",
            'use': "Use the character as bait."
        },
        'next': {
            'interrogate': 'stage_2_interrogate_ambush',
            'release': 'stage_2_release',
            'follow': 'stage_2_follow',
            'use': 'stage_2_use'
        }
    },
    'stage_1_meditate': {
        'text': "They meditate and sense a dark presence nearby. What do they do?",
        'choices': {
            'investigate': "Investigate the presence.",
            'wait': "Wait and observe.",
            'prepare': "Prepare for a confrontation.",
            'leave': "Leave the area immediately."
        },
        'next': {
            'investigate': 'stage_2_investigate',
            'wait': 'stage_2_wait',
            'prepare': 'stage_2_prepare',
            'leave': 'stage_2_leave'
        }
    },
    'stage_2_fight': {
        'text': "They defeat the thugs, but a Sith Lord appears. What do they do?",
        'choices': {
            'fight': "Engage the Sith Lord in combat.",
            'retreat': "Retreat and regroup.",
            'negotiate': "Attempt to negotiate.",
            'seek_help': "Seek help from local allies."
        },
        'next': {
            'fight': 'ending_fight_sith',
            'retreat': 'ending_retreat',
            'negotiate': 'ending_negotiate_sith',
            'seek_help': 'ending_seek_help'
        }
    },
    'stage_2_negotiate': {
        'text': "The thugs agree to cooperate. They reveal a hidden Sith base. What's next?",
        'choices': {
            'infiltrate': "Infiltrate the Sith base.",
            'report': "Report back to the Jedi Council.",
            'trap': "Set a trap for the Sith.",
            'leave': "Leave the area."
        },
        'next': {
            'infiltrate': 'ending_infiltrate',
            'report': 'ending_report',
            'trap': 'ending_trap',
            'leave': 'ending_leave'
        }
    },
    'stage_2_flee': {
        'text': "They successfully flee the scene. They must decide their next step.",
        'choices': {
            'hide': "Find a safe place to hide.",
            'regroup': "Regroup and plan the next move.",
            'call': "Call for reinforcements.",
            'continue': "Continue exploring cautiously."
        },
        'next': {
            'hide': 'ending_hide',
            'regroup': 'ending_regroup',
            'call': 'ending_call',
            'continue': 'ending_continue'
        }
    },
    'stage_2_capture': {
        'text': "They capture a thug who reveals critical information. What's next?",
        'choices': {
            'trust': "Trust the information and act on it.",
            'verify': "Verify the information.",
            'release': "Release the thug.",
            'kill': "Kill the thug to prevent betrayal."
        },
        'next': {
            'trust': 'ending_trust',
            'verify': 'ending_verify',
            'release': 'ending_release',
            'kill': 'ending_kill'
        }
    },
    # More stages can be added here following the same structure
    # ...
    'ending_fight_sith': {
        'text': "They engage in an epic battle with the Sith Lord. Unfortunately, the Sith Lord proves too powerful and they are defeated. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_retreat': {
        'text': "They retreat and regroup, realizing the threat is too great for them alone. They report back to the Jedi Council. The mission is postponed.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_negotiate_sith': {
        'text': "They attempt to negotiate with the Sith Lord, but he sees it as a sign of weakness and attacks. They are defeated. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_seek_help': {
        'text': "They seek help from local allies who agree to assist. Together, they confront the Sith Lord and succeed. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_infiltrate': {
        'text': "They successfully infiltrate the Sith base, gathering valuable information. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_report': {
        'text': "They report back to the Jedi Council with the information. The Council is pleased with their caution. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_trap': {
        'text': "They set a trap for the Sith, but it backfires and they are captured. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_leave': {
        'text': "They leave the area, but are later ambushed by the Sith. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_hide': {
        'text': "They find a safe place to hide and plan their next move. They eventually gather enough information to succeed. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_regroup': {
        'text': "They regroup and come up with a successful plan to defeat the Sith. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_call': {
        'text': "They call for reinforcements, but the message is intercepted. They are captured by the Sith. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_continue': {
        'text': "They continue exploring cautiously and find the Sith base. They manage to defeat the Sith and succeed. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_trust': {
        'text': "They trust the information and act on it, successfully locating and defeating the Sith. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_verify': {
        'text': "They verify the information and proceed cautiously, avoiding traps. They successfully complete the mission.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_release': {
        'text': "They release the thug, but he betrays them to the Sith. The mission fails.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
    'ending_kill': {
        'text': "They kill the thug and proceed with the mission, successfully avoiding any betrayal. The mission is a success.",
        'choices': {
            'restart': "Restart the adventure."
        },
        'next': {
            'restart': 'start'
        }
    },
}

# App layout
app.layout = dbc.Container([
    dbc.Row([
        dbc.Col(html.H1("Star Wars: Underworld Adventure"), className="mb-4")
    ]),
    dbc.Row([
        dbc.Col(html.Div(id='adventure-text'), className="mb-4")
    ]),
    dbc.Row([
        dbc.Col(html.Div(id='choices-buttons'), className="mb-4")
    ]),
    dcc.Store(id='current-stage', data='start'),
    dcc.Store(id='game-over', data=False),
    dcc.Interval(id='interval-component', interval=1*1000, n_intervals=0)
], fluid=True)

@app.callback(
    Output('adventure-text', 'children'),
    Output('choices-buttons', 'children'),
    Input('current-stage', 'data')
)
def update_stage(stage):
    text = adventure[stage]['text']
    choices = adventure[stage]['choices']
    buttons = [dbc.Button(label, id={'type': 'choice-button', 'index': choice}, color='primary', className='me-2')
               for choice, label in choices.items()]
    return text, buttons

@app.callback(
    Output('current-stage', 'data'),
    Input({'type': 'choice-button', 'index': dash.dependencies.ALL}, 'n_clicks'),
    State('current-stage', 'data'),
    prevent_initial_call=True
)
def handle_choice(n_clicks, stage):
    ctx = dash.callback_context
    if not ctx.triggered:
        return stage
    choice = ctx.triggered[0]['prop_id'].split('.')[0]
    choice = eval(choice)['index']
    next_stage = adventure[stage]['next'][choice]
    return next_stage

if __name__ == '__main__':
    app.run_server(debug=True)
