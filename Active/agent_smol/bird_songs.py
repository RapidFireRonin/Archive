"""
Bird Songs Collection
A delightful set of songs for our feathered friends!
"""

class BirdSong:
    def __init__(self, title, lyrics, bird_type):
        self.title = title
        self.lyrics = lyrics
        self.bird_type = bird_type
    
    def display(self):
        print(f"\n{'='*60}")
        print(f"🎵 {self.title} 🎵")
        print(f"For: {self.bird_type}")
        print(f"{'='*60}")
        print(self.lyrics)
        print(f"{'='*60}\n")


# Create a collection of bird songs
bird_songs = [
    BirdSong(
        title="The Robin's Morning Song",
        bird_type="Robins",
        lyrics="""
Wake up, wake up, the sun is bright!
Tweet tweet tweet with all your might!
Red breast glowing in the dawn,
Singing sweetly on the lawn.

Chirp chirp chirp, the day is new,
Morning dew and skies of blue!
Hop and flutter, find a worm,
Life is good when you're a bird!
"""
    ),
    
    BirdSong(
        title="The Sparrow's Dance",
        bird_type="Sparrows",
        lyrics="""
Little sparrow, brown and small,
You're the friendliest bird of all!
Chirp chirp here, chirp chirp there,
Flying freely through the air!

Pecking seeds upon the ground,
Making such a cheerful sound!
In the city, in the park,
Singing from dawn to dark!
"""
    ),
    
    BirdSong(
        title="The Eagle's Soaring Anthem",
        bird_type="Eagles",
        lyrics="""
High above the mountain peaks,
The mighty eagle spreads and seeks!
Soaring high on winds so strong,
This is the eagle's power song!

Wings outstretched, so brave and free,
Master of all that you can see!
Screech and call across the sky,
Noble bird that flies so high!
"""
    ),
    
    BirdSong(
        title="The Hummingbird's Buzz",
        bird_type="Hummingbirds",
        lyrics="""
Buzz buzz buzz, so fast I fly,
Like a jewel in the sky!
Hovering near the flowers bright,
Sipping nectar, pure delight!

Wings that beat so super fast,
Making memories that will last!
Tiny bird with heart so big,
Dancing like a whirling twig!
"""
    ),
    
    BirdSong(
        title="The Owl's Lullaby",
        bird_type="Owls",
        lyrics="""
Hoo hoo hoo, the night is here,
Wise old owl with eyes so clear!
Sitting silent in the tree,
Watching all so carefully.

When the moon is shining bright,
Owl takes flight into the night!
Hunting softly, feathers still,
Gliding over vale and hill.
"""
    ),
    
    BirdSong(
        title="The Parrot's Party Song",
        bird_type="Parrots",
        lyrics="""
Squawk squawk squawk, let's have some fun!
Colors brighter than the sun!
Red and green and blue and gold,
Parrot stories must be told!

Talk and mimic, play all day,
Smart and silly in every way!
In the jungle, in your home,
Parrots never feel alone!
"""
    ),
    
    BirdSong(
        title="The Penguin's Waddle Song",
        bird_type="Penguins",
        lyrics="""
Waddle waddle on the ice,
Penguin life is oh so nice!
Sliding, diving in the sea,
Happy as a bird can be!

Black and white in fancy dress,
You're the cutest, we confess!
Huddle close when winds are cold,
Penguin hearts are brave and bold!
"""
    ),
    
    BirdSong(
        title="The Nightingale's Serenade",
        bird_type="Nightingales",
        lyrics="""
In the evening's gentle glow,
Nightingale sings soft and low,
Melodies so pure and sweet,
Make the starry night complete!

Notes that dance upon the breeze,
Floating through the whispering trees,
Nature's finest singer true,
Every song a gift to you!
"""
    )
]


# Display all songs
print("\n" + "🎼" * 30)
print("  ✨ WELCOME TO THE BIRD SONGS COLLECTION ✨  ")
print("🎼" * 30)

for i, song in enumerate(bird_songs, 1):
    print(f"\nSong #{i}")
    song.display()

# Create a summary
print("\n" + "=" * 60)
print("📊 COLLECTION SUMMARY")
print("=" * 60)
print(f"Total Songs: {len(bird_songs)}")
print("\nBirds Featured:")
for i, song in enumerate(bird_songs, 1):
    print(f"  {i}. {song.bird_type} - '{song.title}'")
print("=" * 60)

print("\n🎵 Thank you for enjoying our Bird Songs! 🎵")
print("🐦 May all birds sing with joy! 🐦\n")