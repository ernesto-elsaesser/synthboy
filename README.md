Pygame has no real-time audio streaming API. It is designed to queue predefined sound effects or sound tracks.

SDL2 is the better interface, but is a system library that requires Python wrappers.

Python is still the easier option, as cross-compiling for the Cortex ARM chip, against the correct
SDL header files, is a major PITA.


