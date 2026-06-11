import os

# Make sure we're in the right place
os.chdir(r'C:\Users\Garrett\Desktop\PRIVATE FOLDER')

# Boatman's Song Collection
# A series of proper sea-worthy tunes

boatman_songs = """
================================================================================
                        THE BOATMAN'S SONG COLLECTION
================================================================================

SONG 1: "PULL THE OARS"
------------------------
(A working shanty for rowing)

Pull the oars, boys, pull them true,
Through the morning mist and dew,
River's calling, work to do,
Pull the oars, boys, pull them through.

Sunrise burning on the bow,
Sweat upon the boatman's brow,
Keep the rhythm, keep the vow,
Pull the oars, boys, pull them now.

When the current's running strong,
And the journey's hard and long,
Sing this old familiar song,
Pull the oars, boys, right the wrong.


SONG 2: "THE FERRYMAN'S LAMENT"
--------------------------------
(A slow, mournful ballad)

I've crossed this river forty years,
Through sunshine, rain, and widow's tears,
I know each rock and every bend,
This old boat's my only friend.

I've carried lovers, hand in hand,
Soldiers marching to foreign land,
Children laughing, old folks weary,
All have crossed when skies were dreary.

The water whispers secrets old,
Of stories that will ne'er be told,
And when my time has come to rest,
The river knows, the river's best.


SONG 3: "WHISKEY AND WAVES"
----------------------------
(A rowdy drinking song)

There's whiskey in my belly and water all around,
My boat's the only tavern that never runs aground!
With a heave and a ho, and a bottle full of cheer,
The boatman's life's the only life, so give me one more beer!

I've seen the ports from here to there,
I've kissed the girls with golden hair,
But when the morning light appears,
I'm back upon my boat, my dear!

So raise your glass to the river wide,
To the boatman's code and the rolling tide,
We'll drink tonight till the barrel's dry,
Then row tomorrow 'neath the sky!


SONG 4: "THE DOCK AT SUNSET"
-----------------------------
(A peaceful evening tune)

When the day is done and the sun sinks low,
I tie my boat where the willows grow,
The water's calm, the world's at rest,
Of all the places, home is best.

The ripples dance in orange light,
As day gives way to gentle night,
My pipe is lit, my work is through,
The dock at sunset, faithful and true.

Tomorrow brings another ride,
Another journey on the tide,
But now I sit and watch the stars,
A boatman's peace, away from wars.


SONG 5: "THE STORM CHANT"
--------------------------
(A powerful song for rough weather)

When thunder rolls and lightning cracks,
And wind tears at the boatman's back,
Hold the tiller, grip it tight,
We'll make it through this savage night!

The river's angry, waves are high,
But boatmen don't give up or cry,
We've sailed through worse, we've faced the test,
The storm will break, we'll have our rest!

With water crashing, cold and mean,
The fiercest fight you've ever seen,
But steady hands and hearts of oak,
Will save us from the tempest's stroke!


SONG 6: "DAUGHTER OF THE RIVER"
--------------------------------
(A love song)

I met a girl down by the shore,
With eyes as blue as ocean's floor,
She smiled at me, my heart took flight,
Daughter of the river, pure and bright.

She waved goodbye as I pushed off,
And though the journey would be rough,
I knew I'd come back home to her,
My river's daughter, soft as fur.

The miles I travel, far and wide,
Mean nothing 'gainst the rising tide,
Of love that keeps me rowing back,
To her sweet face and hair of black.


SONG 7: "THE OLD BOATMAN'S WISDOM"
-----------------------------------
(A teaching song)

Listen close, young boatman green,
To words of wisdom, tried and clean,
The river teaches those who hear,
Respect the water, have no fear.

Never fight against the flow,
Work with nature, then you'll know,
The secrets of the winding stream,
Are deeper than they first may seem.

Your boat's your life, so treat her well,
Patch her up and know her smell,
She'll carry you through thick and thin,
A loyal friend through discipline.


SONG 8: "HOMEWARD BOUND"
-------------------------
(A hopeful journey's end song)

The cargo's loaded, oars are ready,
Keep your hand and judgment steady,
One more trip before the snow,
Homeward bound, it's time to go.

The children wait upon the shore,
My wife stands watching at the door,
Each pull brings me closer still,
Past the bend and up the hill.

Homeward bound, the sweetest sound,
When wheel and river both are round,
The boatman's pay is honest work,
But family's gold that never lurks.

================================================================================
                              END OF COLLECTION
================================================================================

These songs are the property of river folk and sea dogs everywhere.
May they serve you well on the water.

- Written by a gruff old songwriter who knows the water
"""

# Save to a text file
with open('boatman_songs.txt', 'w') as f:
    f.write(boatman_songs)

print(boatman_songs)
print(f"\n\n✓ Songs saved to 'boatman_songs.txt' in {os.getcwd()}")