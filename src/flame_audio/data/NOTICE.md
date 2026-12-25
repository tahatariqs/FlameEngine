# What Flame Audio ships that somebody else made

**ear.npz** holds the trained weights of YAMNet, a sound classifier by Google, from the TensorFlow Models repository, in half precision and in a different file layout. YAMNet is licensed under the Apache License 2.0 (https://www.apache.org/licenses/LICENSE-2.0). It was trained on AudioSet (https://research.google.com/audioset/); the names of its classes come from the AudioSet ontology, licensed CC BY-SA 4.0.

Flame uses it for one thing: to say what a sound is likely to be taken for. It runs on your own computer. Nothing it was trained on is in Flame, and no sound Flame makes contains any recording.
