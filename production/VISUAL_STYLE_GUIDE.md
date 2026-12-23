# Visual direction — In This Town

This is the mandatory art-direction brief for every generated episode. It describes an original Roblox-inspired 3D story, not a frame-for-frame copy of another creator's work.

## Output contract

- Portrait 9:16 composition, 1080×1920 final delivery, 24 fps.
- H.264 MP4, AAC audio, consistent loudness, no black frames, no missing media.
- Scene duration follows the story plan. Do not shorten a scene merely to make rendering faster.
- Every scene has a deliberate establishing, two-shot, over-the-shoulder, close-up, or reaction composition. Do not use the same static wide camera for the entire episode.
- Captions are high-contrast, readable on a phone, inside title-safe margins, and visible only during their corresponding scene.

## Character art direction

Characters must be recurring, recognisable cast members—not interchangeable coloured mannequins.

- Use stylised toy-like proportions: oversized expressive head, compact torso, clearly separated arms and legs, hands, feet and shoes.
- Each named character has a stable silhouette, skin tone, hairstyle, outfit palette, accessories and facial identity across all scenes.
- Model hair as a deliberate hairstyle with a readable silhouette, fringe/locks where appropriate, not one flat cap.
- Faces need visible eyes, brows, nose and mouth. Expressions must change with the story beat (curiosity, surprise, worry, relief, confidence), not remain a permanent smile.
- Clothing needs layered details: collar, sleeves, hems, pockets, seams, shoe soles and character-specific accessories.
- Rig characters so shoulders, elbows, hips, knees, head and torso can move independently. Avoid rotating whole rectangular limbs around their centre as the only acting.
- Walking needs a repeating, phase-offset gait with foot contact. Dialogue needs gestures and head turns. Reactions need distinct poses and timing.

## Environment art direction

Build a designed, populated world rather than a few coloured cubes.

- Every story location must have a location-specific set: school interior/exterior, street, home, shop, hall or town square as the script requires.
- Dress each set with foreground, midground and background layers: architecture, doors, windows, signs, furniture, vegetation, pavement, props and small ambient details.
- Use coherent scale, materials, bevels, texture variation and lighting. Keep props out of character paths and camera sightlines.
- Use a consistent colourful palette, warm key light, soft fill, contact shadows and restrained atmospheric depth.
- Maintain spatial continuity when returning to a location. Do not randomly move buildings, props or characters between shots.

## Cinematography and editing

- Establish geography with a wide shot, then use medium two-shots, over-the-shoulder dialogue coverage, close-ups and reaction inserts.
- Frame the speaking or reacting character; keep faces and important props visible. Avoid cutting off heads, feet or subtitles.
- Use motivated camera moves: gentle push-ins, pans, tracking and reframing. Avoid arbitrary drift or camera motion that does not support the story.
- Animate characters with anticipation, action and settling. Use eased motion, foot planting, hand gestures, gaze direction and body turns.
- Use cuts or short motivated transitions at beat changes. Avoid abrupt camera teleporting within a continuous shot.
- Match the visual action to the exact scene description and dialogue; never substitute generic idle movement for the planned action.

## Caption and sound direction

- Caption the key spoken line or concise story beat, not a full paragraph.
- Use a bold sans-serif typeface, thick dark outline or high-contrast backing, consistent sizing and safe margins.
- Keep each caption synchronized with its dialogue beat and hide both text and backing outside that scene.
- Final delivery needs dialogue/voice performance, scene-appropriate ambience and restrained sound effects. Music must be original or properly licensed. Never claim an audio track exists when the render is silent.

## Automated acceptance gates

A green CI result only means the tested pipeline completed. It is not proof of visual similarity. Before a release is called reference-quality, inspect the rendered MP4 and verify:

1. It is a real playable video with correct portrait dimensions, frame rate and full planned duration.
2. Every scene contains the correct cast, location, action and caption.
3. Character identity, clothing and positions remain continuous.
4. Faces and body language visibly communicate the scene's emotion.
5. The camera changes composition intentionally and keeps subjects in frame.
6. Environments have designed detail and depth, not placeholder geometry.
7. Captions are readable and do not overlap faces or important action.
8. Dialogue, ambience and effects are present, synchronized and balanced.
9. No render errors, missing assets, frozen shots, accidental overlaps or visual glitches remain.

Do not mark the output as final until a human has watched the complete encoded MP4 and checked representative frames from every scene. Keep a preview artifact available for review.
