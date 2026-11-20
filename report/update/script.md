# Project update: talk script

An 8-minute talk (± 15 s) for an audience with no background in image processing, written the way
people talk. Read it as written. [Brackets] say where to point; they are not spoken. We say each
error rate as "wrong characters out of every 100" (0.63 on a slide = 63 out of 100). 1,056 words,
about 8 minutes at a calm 130 words per minute.

| # | Slide | Speaker | Time |
|---|---|---|---|
| 1 | Title | Jiawei | 0:20 |
| 2 | Objective | Jiawei | 0:55 |
| 3 | A: angle | Zhuohan | 0:55 |
| 4 | B: blur | Yibo | 1:00 |
| 5 | C: reflections | Jiawei | 1:00 |
| 6 | Datasets | Zhuohan | 0:50 |
| 7 | Results A | Zhuohan | 0:55 |
| 8 | Results B | Yibo | 0:50 |
| 9 | Results C | Jiawei | 0:45 |
| 10 | Next steps | Yibo | 0:30 |
| | Total | | 8:00 |

## 1 · Title (Jiawei)

Hi everyone, I'm Jiawei, and this is Zhuohan and Yibo. Quick question: who here has taken a phone
photo of a computer screen, just to grab the text later? Probably all of us. That's what our
project is about.

## 2 · Objective (Jiawei)

Maybe it was a slide in class, or an error message you wanted to look up. The hard part is getting
the text back out. Programs that read text from pictures are called OCR, and on screen photos they
make a lot of mistakes. So our idea is simple: leave the OCR alone, and clean up the photo first.
[Point to the top row.] Three steps: straighten the screen, remove the reflections, remove the
blur. For each step we try two things: a classic method adapted to screens, and a neural network.
To score them, we use pages where we know the text, and count the wrong characters. A score of 0.1
means about 10 wrong out of every 100. Lower is better.

## 3 · Artifact A: the angle (Zhuohan)

Thanks, Jiawei. I'll start with the angle. Nobody holds their phone perfectly straight, so the
screen comes out slanted, with the desk around it. Left like that, about 63 out of every 100
characters are wrong. To fix it, we find the four corners and stretch the screen back into a
rectangle. Method one comes from scanner apps: grab the biggest four-sided shape. On screens, that
fails. [Point to the orange box.] Here it grabbed a single word, because screens are full of
rectangles and dark-mode edges are faint. So we look for long straight lines, even faint ones, and
pick the four with an even border around them. Method two is a neural network. It saw two thousand
simulated photos and learned to point straight at the corners.

## 4 · Artifact B: blur (Yibo)

Thanks, Zhuohan. My part is blur, from bad focus or a shaky hand. Letters smear together, so an "e"
starts to look like a "c". With strong blur, about 70 out of every 100 characters are wrong. And
every photo smears differently: round spots when it's out of focus, squiggles when your hand
shakes. Method one, by Pan and others, takes turns guessing the smear and the sharp text. But it
expects some pixels to be pure black, and on a screen, nothing is. So we first check if the page is
light or dark, and shift the brightness until the background sits at zero. Method two is a neural
network. It learned from about a thousand blurry and sharp pairs to sharpen directly, no guessing.

## 5 · Artifact C: reflections (Jiawei)

My part is reflections. Lamps and windows bounce off the glossy screen and wash out the text. Under
a strong lamp, 40 out of every 100 characters are wrong. Method one is the standard fix for paper:
divide by the background brightness. On paper, light only makes things brighter or darker, so that
works. But a screen makes its own light, and a reflection adds light on top, like fog. [Point to
the formula.] Dividing can't remove added fog. So in each small area, we measure the darkest and
brightest level. Subtract the darkest, and the fog is gone. Divide by the gap, and the brightness
evens out. It works in dark mode too. Method two is a neural network. It learned from 1,200
examples how much fog to remove and how much to brighten each area.

## 6 · Datasets (Zhuohan)

So where do our photos come from? First, a simulator. It draws screen pages where we know every
word, from documents to code, and turns them into realistic phone photos with tilt, blur,
reflections and noise. Because we know the right text, we can score every method exactly. Each
problem gets up to 180 test photos and over a thousand training photos. Second, a public set of 150
phone photos of paper documents. We use it to check that our screen tricks don't break on paper.
And third, our own photos: we put our page on a laptop screen and take pictures of it. We're aiming
for about 50 each, and we have three so far.

## 7 · Results A: the angle (Zhuohan)

Here's how the angle methods did, on 120 simulated photos. Shorter bars mean fewer mistakes. With
no correction, 63 out of 100 characters are wrong. The scanner method finds the screen in less than
half the photos, and in just one dark page out of ten. Ours finds it 99 percent of the time, and
the errors drop to 11. With perfect corners, it would be 8. The neural network finds every screen
and gets 15, about the same as ours. [Point to the top row.] Here the scanner grabs a grey patch.
This is also our one miss, so the network does better here. [Point to the bottom row.] And on our
real photo, the scanner and the network actually win. We still need to figure out why.

## 8 · Results B: blur (Yibo)

For blur, we tested 180 simulated photos. With no deblurring, 36 out of 100 characters are wrong.
Pan's original method actually makes it worse, 40, because it messes up light pages. Ours gets 31.
Most of that gain comes from dark pages, which go from 45 down to 27. To be honest, across all
photos, our gain over doing nothing could still be luck. The neural network does about as well as
ours, and it also helps on light pages. If we knew the exact smear, we'd get 18, so there's still
room. [Point to the bottom row.] On our real blurry photo, ours does best: 23, versus 29 for Pan
and 34 with no deblurring.

## 9 · Results C: reflections (Jiawei)

For reflections, again 180 simulated photos. With no correction, 23 out of 100 characters are
wrong. Division, the paper method, makes it worse, 37, because it wrecks dark pages. Ours gets 6,
almost as good as a clean photo with no reflection at all. The neural network gets about 14. On
normal light pages, plain division works just as well as ours. Where we really win is dark mode.
[Point to the middle row.] On this dark page, the other methods fall apart, and ours gets every
single character right. [Point to the bottom row.] And on this real photo with a lamp spot, ours
and division come out about the same.

## 10 · Next steps (Yibo)

So what's next? Most of our numbers come from simulated photos, and real photos might be harder. So
next, each of us takes about 50 real photos, starting with dark pages and strong reflections. We'll
run every method on them and fix whatever breaks. After that, we'll put the three steps together
into one pipeline. That's it from us. Thanks for listening, and we're happy to take questions.
