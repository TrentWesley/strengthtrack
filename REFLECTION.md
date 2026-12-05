# StrengthTrack – Final Project Reflection


## 1. What You Misjudged

One thing I misjudged was how much work would go into keeping workouts organized. In my original proposal, I stated, “This will give users an additional way to keep their training organized.” I originally thought that keeping workouts organized would come naturally as the application was developed. However, during manual testing, I realized how important it was for users to have control over their workout templates. This included being able to reorder templates, rearrange exercises, change workout names, and edit sets, repetitions, and RPE values.
During Phase 9, I noticed that my workout templates were automatically organized alphabetically rather than in the order I wanted. I directed Claude to implement a feature that allowed users to rearrange their templates and save their preferred order. This change is documented in Session 16 of PROMPTS.md. This experience taught me that creating a simple and organized application requires more planning and attention to the user's experience than I originally expected.


## 2. When You Overrode the Agent

One important correction I made was during the technical research stage, which is documented in Session 3 of PROMPTS.md (line 178). Claude originally recommended using foreign-key row models rather than explicit many-to-many relationships. However, I recognized that this approach did not clearly demonstrate both types of database relationships required for the assignment.
I directed Claude to use Django's ManyToManyField with explicit intermediary models for workout templates and exercises, as well as workout sessions and exercises. This allowed multiple workouts to contain the same exercises while still maintaining information specific to each workout, such as exercise order and training targets.
I made this correction because I wanted to ensure that my application met the technical requirements while maintaining an organized database structure. This experience showed me the importance of reviewing Claude's recommendations instead of automatically accepting every decision it makes.


## 3. Your Least Confident Area

The area of my application that I am least confident about is video uploads and playback. Although I successfully tested uploading and playing videos, I am still concerned about potential issues users could experience with video quality, lagging playback, large file sizes, and longer recordings. I also understand that videos recorded on different devices may use different formats or codecs that could cause compatibility issues.
The application currently accepts MP4 and MOV files with a maximum upload size of 100 MB. However, I did not test video uploads on a physical phone or verify MOV playback. These testing limitations are documented in the Phase 8 verification notes and Session 15 of PROMPTS.md.
If I had more time to improve StrengthTrack, I would test videos recorded on different phones, test longer recordings and larger files, and evaluate playback across different browsers. I would also research whether video compression could improve playback and reduce storage requirements without significantly reducing video quality.
Since reviewing lifting technique is one of the main reasons I wanted to include video uploads, I would want to make sure this feature is reliable before making the application available to a larger group of users.


## 4. Then and Now

One thing I did significantly better on this assignment compared to my first assignment, the Personal Website project, was staying organized throughout the development process. During my first assignment, I was still learning how to use Claude and did not fully understand the purpose of the different skills or when I was supposed to use them. With StrengthTrack, I felt that I had a much better understanding of the engineering workflow and how to direct Claude throughout each stage of development.
I was more organized when conducting research, reviewing prototypes, creating the PRD, and developing the implementation plan. I even used Claude to create a schedule that outlined which implementation phases I should complete each day to help me manage my time. Although I ended up working ahead of the schedule, having a plan helped me stay organized and understand how much work remained. My phased implementation plan and development schedule are documented in Session 7 of PROMPTS.md.
I also became more comfortable reviewing Claude's work, requesting changes, and manually testing features before approving each phase. This assignment helped me realize that Claude can assist with much more than writing code. It can also help with planning, research, testing, documentation, and time management. Compared to my first assignment, I feel much more confident in my ability to direct an AI agent and manage a software development project from beginning to end.
