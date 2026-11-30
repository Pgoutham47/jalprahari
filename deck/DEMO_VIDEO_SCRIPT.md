# JalPrahari demo video: plan and script

**Target length:** about 2 min 45 s (keep it under 3 minutes).
**Story:** the outbreak happened, the warning signs were in the complaints, and here is the system that would have connected them and made people act.
**Record:** the local server with Claude switched on, so the engine chip reads *Claude · claude-opus-5-5*. Use the hosted demo only as a backup.

## Before you record (10 minutes)

1. **Reset the demo data** so every alert starts as *Awaiting acknowledgement*: stop the server, delete `data/jalprahari.db`, then start it again:
   ```bash
   .venv/bin/python -m jalprahari.server
   ```
   (`ANTHROPIC_API_KEY` is read from `.env`.)
2. **Open a fresh window** at http://127.0.0.1:8000: a Chrome guest or incognito window, so the welcome screen appears and no earlier clicks are remembered.
3. **Set up the window:** full HD, browser zoom 100%, bookmarks bar hidden. Turn on Do Not Disturb.
4. **Allow the microphone** on localhost once before recording: click *Speak* in the Intake tab and accept.
5. **Set the operator name:** top right, click *Duty officer* and change it to *Zonal engineer, Zone 2*. The activity log then reads well.
6. **Set replay speed** to **2×** (bottom left).
7. **Use one recorder:** QuickTime (File → New Screen Recording) or OBS. Use an external mic or earphones, in a quiet room.
8. **Rehearse once.** Every step below runs in under a second except the Claude calls (about 2 to 4 s each). If you narrate while they load, nothing needs cutting.

## Shot list

| Time | On screen (what to click) | Narration (say this, roughly) |
|---|---|---|
| **0:00–0:15** | Welcome screen. Let it sit. | "In December 2025, people in Bhagirathpura, Indore complained for two weeks that their tap water was foul. Every complaint was closed on its own. Sewage was leaking into the main. Over 1,400 people fell ill and 15 died." |
| **0:15–0:28** | Point at the three steps on the welcome screen. | "The warning signs were in the complaints. Nobody connected them. JalPrahari is that missing layer: it reads every complaint, spots clusters early, and makes the right people act." |
| **0:28–0:40** | Click **Watch the Bhagirathpura replay**. The map flies to Bhagirathpura and the story caption appears. | "This is a replay of eight weeks in Indore. The complaints are simulated, modelled on the real timeline, because no public complaint data exists." |
| **0:40–0:55** | Click **Continue**. The replay pauses on **14 Dec · Watch**. Point at the purple dots and the KPI strip. | "On the 14th, three households report bad water in three days. Normally it's almost zero. JalPrahari raises a Watch and gives the zonal engineer a task: test chlorine, call the residents back. That's 13 days before anyone falls ill." |
| **0:55–1:10** | **Continue** to **16 Dec · Warning**. Point at the alert card: risk bar, Hindi actions, escalation ladder. | "Two days later it's a Warning. The main here is old and crosses a sewer line, so the risk jumps. Flushing, tankers and a boil-water advisory go out in Hindi and English. If nobody acknowledges, it escalates to the zonal officer, then the Additional Commissioner." |
| **1:10–1:20** | **Continue** to **27 Dec**. Point at the *What really happened* box and the red clinic line on the chart. | "The 27th is when people actually fell ill. In the replay, the system had been warning for 11 days." |
| **1:20–1:40** | Click **Exit story**. Drag the slider back to **20 Dec**. On the alert, click **Acknowledge** → **Assign team** (type `Zone 2 water team`, Save) → **Log chlorine test** (type `0.1`, Save). | "Officers act right here. Acknowledge, and the escalation stops. Assign the team. Log the chlorine reading. 0.1 milligrams per litre is flagged as too low. Every step is logged with who did it." |
| **1:40–1:55** | Open **Phones** → **Citizen**, then **Zonal engineer**. | "Citizens aren't left out. This resident's ticket was closed with 'supply is normal'. JalPrahari flags that closure and asks on WhatsApp: was it really fixed? They say no, and the ticket reopens. The engineer gets the alerts with a checklist." |
| **1:55–2:20** | Open **Intake**. Click **Speak** and say in Hindi: **"नवलखा में दो दिन से नल का पानी पीला और बदबूदार आ रहा है"**. Wait for the result card and the map pin. | "New complaints arrive by WhatsApp, the 311 app or voice. Claude reads Hindi, Hinglish and English, even with typos and misspelt places. It finds the issue, the locality and the severity, drops it on the map, and replies to the citizen in Hindi." |
| **2:20–2:32** | Open **Closures** → **Check a closure note** → **Check closure** (the fields are pre-filled). | "And this is the accountability piece. A water-quality complaint closed with 'resolved' and no test gets sent back, and Claude explains why." |
| **2:32–2:45** | Click **Daily brief** (top right) for 2 seconds, close it, then open **Results**. | "A one-page brief for the commissioner every morning. On messy real-world text, Claude understands 100 percent of our test complaints, against 68 percent for keyword rules. JalPrahari: no new sensors, just the complaints Indore already gets, connected in time." |

End on the Results tab or the GitHub page for 2 seconds.

## If something goes wrong while recording

- **The microphone doesn't work:** click the **Hinglish** example link under the text box instead. Same result, typed.
- **A Claude call is slow:** keep talking. Results usually arrive within 4 seconds. If the API is down, the app falls back to the offline engine on its own, and the engine label on the card shows which one was used.
- **You clicked something by mistake:** pause the recording, fix it, then resume. QuickTime and OBS can both trim afterwards.
- **The local server is not available:** record https://pgoutham47.github.io/jalprahari/ instead. Everything works except Claude: the intake and closure checks use the offline engine. Skip the "Claude reads…" line, or say "on the server this uses Claude".

## After recording

1. **Trim** the start and end. No music is needed; if you add any, keep it very quiet under the voice.
2. **Upload to YouTube as Unlisted** (or to Google Drive with "Anyone with the link can view"). Title: *JalPrahari · Build 2036 · Team Against Default*.
3. **Open the link in an incognito window** to make sure it plays without signing in.
4. **Paste the link** into the submission form's *Demo Video Link* field and onto page 13 of the deck (the red line), then export the PDF again.

## Phrases to avoid

- "This would have saved lives." Say "in our simulation, the warning came 11 days before the first illness".
- "Real data." Always say "simulated complaints modelled on the real timeline".
- "100% accurate." Say "100% on our test complaints, against 68% for keyword rules".
