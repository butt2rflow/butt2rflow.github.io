---
title: "Motion from 3D, Looks from References"
nav_title: "3D Previs for AI Video"
date: 2026-12-03
tags: [rtx-3090, video-generation, previs, isaac-sim, blender, minimax-h3, ltx-2-5]
lang: en
description: "Describe a motion to a video model in words and it moves differently every time. So I built rough 3D scenes in Isaac Sim and Blender to fix the motion and the layout, and let reference images supply the looks. What worked, and where I went in circles, on a robot-arm shot and a golf-range clip."
---

# Motion from 3D, Looks from References

![Left, the depth video of two robot arms rendered by the simulator; middle, a shot made by pasting the 3D render into the first frame; right, the same shot redone from reference images](../assets/previs/s06-three-ways.jpg)

*Left is the depth video from the simulator. The middle shot started from the 3D render pasted into the first frame; the right one got its looks from reference images instead. The people are AI-generated.*

The middle and the right move the same way. Yet the middle robot looks like a toy, and the right one looks like it really sits in the classroom. It took several more takes to work out why.

The robot course promo has a shot where a child moves the black leader arm and the white follower arm copies it. Write "the follower follows the leader" and a video model will make it follow, more or less. But the bases slide, or an arm bends the wrong way. In the [previous post](ltx-vs-h3.md) I fixed the first frame to keep the bases in place; even then, the most I could get was an arm that moved "only a little".

## Borrowing a trick from film

Before an expensive shot, film crews shoot it first in rough 3D. That's previs. It only settles where the camera goes and where people stand; the real look comes later.

Video models have the same route. The Fun ControlNet for MiniMax H3 feeds in structure frame by frame. Give it a depth video (a grey video where near things are bright and far things are dark) and it follows what is near and what is far. Then the 3D decides the motion and the model only paints the surface.

I rendered the robot arms in NVIDIA's robot simulator, Isaac Sim, feeding in joint values recorded during real teleoperation (a person moving the leader arm by hand to steer the follower) so the leader and follower move together the way they really do. I fitted the sim camera to where the two bases sit in the first frame and hid props, like the mat, that aren't in the picture.

<video muted loop playsinline controls preload="metadata" poster="../../../assets/previs/s06-depth-to-video-poster.jpg" src="../../../assets/previs/s06-depth-to-video.mp4" style="width:100%" aria-label="Depth video and generated result side by side"></video>

*The depth video on the left sets the motion; the right is what H3 made. Brighter means closer.*

## Paste in CG and you get CG

At first I cut the two arms out of the 3D render, pasted them into the original picture, touched it up with the image model FLUX, and gave that to the video model as its first frame. The arms moved big along the depth, and the bases stayed put. But all the way through, the robot looked like composited CG. The first frame was CG, so the model kept drawing CG.

Then I remembered what previs is for: the 3D only sets the motion, and the realistic look goes on at the end. So I dropped the first frame altogether and switched to H3's Ref2VA mode: the original scene and crops of the leader and follower went in as reference images, and the depth video was used for motion only. The robots came back as real as in the first picture, with the previs motion intact. That version went into the promo.

One take took about a minute and a half on a single 3090. GPU memory came close to the 24 GB limit, and one run makes only a little over five seconds.

## The range clip, in Blender

The second job was a setup clip for the golf sensor glove post: the camera circles the R10 launch monitor behind the ball, the phone on a tripod in front of the golfer, and the golfer swinging. This time the subject was a person, not a robot, so I built it in the 3D program Blender. Mat, ball, R10, phone and tripod are simple shapes, and the golfer is a mannequin following joint motion taken from a real swing.

![The Blender previs laid out one frame per second: the mat and mannequin from above, the R10, the phone on a tripod, the mannequin swinging](../assets/previs/glove-blender-previs.jpg)

*The Blender previs. Only depth and outlines from this render go to the model.*

I went through close to 40 takes here, and hit several things in turn.

The first shot looked almost straight down. From that angle the capsule mannequin read as a person lying on the ground, and H3 added a second, standing golfer. An abstract previs gets misread. I moved to a three-quarter view where the figure clearly stands.

I also tried a more realistic 3D human from MPFB, a human-model add-on for Blender. The swing was right, but the render looked like a cheap game character and was out at first sight. A 3D human like that is motion input for the model, not something to show.

Faces were a resolution problem. At 864×480 a full-body golfer's face is barely 30 pixels, and in the downswing it smeared or turned into someone else. At 1280×720 it was sharp on the first try.

What never worked was the small props. H3 followed the moving person and the camera path well. But palm-sized things like the R10 and the phone got moved, doubled, or swapped with each other the moment they overlapped on screen. A higher resolution and a stronger control didn't change it. Listing what wasn't there ("no launch monitor, no pile of balls") brought it in instead. The prompt should only describe what is there.

In the end I didn't hand the parts that need exact placement to AI. The camera move uses the Blender model render as is, and only the face-on swing was made with high-resolution H3 and joined on. That's the setup clip in [Part 7](aip-songyul-glove.md).

## A reference LoRA on LTX

I tried the same with LTX-2.5. LTX has the MSR LoRA, which lets it take several reference images (up to five). A LoRA is a small add-on trained on top of a big model. I gave it one AI-made golfer photo and one photo of the wrist sensor.

![Left two, the reference images (golfer, sensor); middle, the LTX MSR result; right, the H3 result from the same references](../assets/previs/refs-msr-vs-h3.jpg)

*The two on the left are the references. Middle is LTX MSR, right is H3 Ref2VA. The golfer is AI-generated.*

The face and clothes stayed almost the same to the end; LTX keeps a person consistent well. But the sensor case that belongs on the back of the hand became a separate box held in the hand. The arm in the worn photo I gave first jumped straight into the opening frames, so references should be cropped to the object alone. And writing "tripod" in the prompt produced a tripod, even as "no tripod".

I ran H3 Ref2VA with the same two images. It took under a minute (LTX nearly three at high resolution), held one continuous shot, and put the case on the back of the hand, though the strap ended up on the other wrist. So H3 gets the shots where a product or prop matters, and LTX MSR helps with high-resolution shots where only the person has to stay consistent.

## Luck still plays a part

Even with previs, the realism pass is still part luck. The same depth video gives a different face and different props on every seed (the random starting value). But the motion, at least, no longer has to be left to luck.

**Related** [Why I Used LTX for the Robot Arm and H3 for the Classroom](ltx-vs-h3.md) · [AI in Pictures Part 7: Can One Person Build a Product End to End?](aip-songyul-glove.md)
