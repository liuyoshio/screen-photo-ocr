# Project update: talk script

An 8-minute talk (± 15 s) for an audience with no background in image processing. Read it as
written. [Brackets] say where to point; they are not spoken. We say each error rate as "wrong
characters out of every 100" (0.63 on a slide = 63 out of 100). 1,048 words, about 8 minutes at a
calm 130 words per minute.

| # | Slide | Speaker | Time |
|---|---|---|---|
| 1 | Title | Jiawei | 0:20 |
| 2 | Objective | Jiawei | 0:50 |
| 3 | A: angle | Zhuohan | 0:55 |
| 4 | B: blur | Yibo | 0:55 |
| 5 | C: reflections | Jiawei | 0:55 |
| 6 | Datasets | Zhuohan | 0:50 |
| 7 | Results A | Zhuohan | 0:55 |
| 8 | Results B | Yibo | 0:50 |
| 9 | Results C | Jiawei | 1:00 |
| 10 | Next steps | Yibo | 0:30 |
| | Total | | 8:00 |

## 1 · Title (Jiawei)

Hi everyone. I'm Jiawei Liu, and with me are Zhuohan Zhou and Yibo Xu. Our project is about
something most of us do every day: we take a phone photo of a computer screen, and later we want
the text from it.

## 2 · Objective (Jiawei)

Maybe you photographed a slide or an error message to copy the text later. A program that turns a
picture of text into real text is called OCR. OCR works well on clean scans, but on photos of
screens it makes many mistakes. Our idea: we keep the OCR program as it is, and clean up the photo
first. [Point to the top row.] In three steps: straighten the screen, remove the reflections, and
remove the blur. Then a free OCR program, Tesseract, reads the text. To score it, we use pages
whose text we know, and count the wrong characters. A score of 0.1 means about 10 wrong characters
out of every 100. Lower is better.

## 3 · Artifact A: the angle (Zhuohan)

Thanks, Jiawei. My part is the angle. Phones are rarely held straight, so the screen looks slanted,
with the room around it: about 63 of every 100 characters come out wrong. The fix: find the four
corners of the screen and stretch it back into a rectangle. Scanner apps do this for paper by
taking the biggest four-sided outline. On screens that fails. In dark mode the edge is faint, and
the screen is full of other rectangles. [Point to the orange box.] Here it picked one word. Ours
finds long straight lines, even faint ones, and picks the four lines with an even frame around
them, because every screen has a frame. We also trained a neural network to find the corners.

## 4 · Artifact B: blur (Yibo)

Thanks, Zhuohan. My part is blur, from bad focus or a shaking hand. Letters smear, so an "e" looks
like a "c". With strong blur, about 70 of every 100 characters are wrong. To undo it, we must guess
how the picture was smeared. [Point to the bottom strip.] These are examples: round spots for bad
focus, squiggles for shaking. A classic method by Pan and others guesses the pattern and the sharp
text in turns. It expects some pixels to be exactly black, at zero. On a screen photo nothing is
pure black, and dark mode even has light text. So we first check if the page is light or dark, and
rescale the brightness so the plain background sits exactly at zero. We also trained a neural
network.

## 5 · Artifact C: reflections (Jiawei)

My part is reflections. Lamps and windows reflect on the glossy screen and wash out the text. Under
a strong lamp, 40 of every 100 characters are wrong. Paper methods divide by the background
brightness, since on paper light only makes things brighter or darker. But a screen shines by
itself, and a reflection adds light on top, like fog. [Point to the formula.] The camera sees the
content times the backlight, plus the reflection. Dividing cannot remove added fog. So in each
small area we measure the darkest and brightest level. We subtract the darkest, which removes the
fog, and divide by the gap, which evens out the light. This works in dark mode too. A neural
network learns the same two corrections.

## 6 · Datasets (Zhuohan)

Where do our photos come from? First, a simulator. It draws screen pages with known text, from
documents to code and spreadsheets, and turns them into realistic phone photos with tilt, blur,
reflections and noise. Since we know the right text, we can score every method exactly. Each
problem has up to 180 test photos and over a thousand training photos. Second, a public set of 150
phone photos of paper documents. It checks that our screen tricks still work on paper. Third, our
own photos: we show our page on a laptop and photograph it. We plan about 50 per person, and we
have three so far.

## 7 · Results A: the angle (Zhuohan)

Here are the results for the angle, on 120 simulated photos. Shorter bars mean fewer mistakes.
Without correction, 63 of every 100 characters are wrong. The scanner method finds the screen in
less than half of the photos, and in only one dark page out of ten. Ours finds it in 99 percent,
and the errors drop to 11. With perfect corners, it would be 8. The neural network finds every
screen and gets 15, about as good as ours. [Point to the top row.] Here the scanner grabs a grey
patch. This is also our only miss, so the network reads it better. [Point to the bottom row.] On
our real photo, the scanner and the network win. We still need to find out why.

## 8 · Results B: blur (Yibo)

For blur, we tested 180 simulated photos. Without deblurring, 36 of every 100 characters are wrong.
Pan's original method makes it worse, 40, because it damages light pages. Ours gets 31. The gain
comes from dark pages, which go from 45 down to 27. Over all photos, though, our gain over doing
nothing could still be chance. The neural network does about as well as ours, and it also helps
light pages. If we knew the true smear pattern, we would get 18, so there is room left. [Point to
the bottom row.] On our real blurry photo, ours is the best: 23, against 29 for Pan and 34 without
deblurring.

## 9 · Results C: reflections (Jiawei)

For reflections, again 180 simulated photos. Without correction, 23 of every 100 characters are
wrong. Division, the paper method, makes it worse, 37, because it ruins dark pages. Ours gets 6,
almost as good as a clean photo with no reflection. Another classic filter, called homomorphic, and
the neural network both get about 14. On ordinary light pages, plain division is as good as ours.
Our big win is dark mode. [Point to the middle row.] On this dark page, the other methods fail, and
ours gets every character right. [Point to the bottom row.] This is a real photo with a lamp spot.
Our first version left a grey ring around the spot. We fixed it after seeing this photo, so we mark
the fix with a dagger. Still, division reads this photo a bit better: 15 against 17.

## 10 · Next steps (Yibo)

What's next? Most of our numbers come from simulated photos, and real ones may be harder. So until
November 26, each of us takes about 50 real photos, dark pages and strong reflections first. Then
we test every method on them and fix what breaks. In early December, we join the three steps into
one pipeline. The final report is due December 11. Thank you, and we're happy to take questions.
