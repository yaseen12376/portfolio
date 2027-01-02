/**
 * What the models' chapters say: the captions and hints of the three stages'
 * (their names are in projects.js, where the stages print them), and the
 * whole of the jars'. An open case study reads them, and a live model knows
 * its parts by them; nothing on the page as it first comes does. So they come
 * with the page's second file (src/rest.js) and are put into the projects as
 * soon as it is there.
 *
 * (Whoever wants the projects whole, the checks for one, takes them from here.)
 * Same rules as projects.js: one chapter per real feature, numbers only from
 * the metrics and limitations on the page, no em or en dashes.
 */
import { projects } from './projects.js';

/** By the scene's id, then the chapter's. */
const scenes = {
  'retail-analytics': {
    cameras: {
      caption: 'Every camera has a role the platform acts on: entrance, checkout, floor, stockroom, staff only and perimeter. Each also watches its own picture: covered, knocked or blurred for 30 s, and its counts are marked suspect.',
      hint: 'Pick a camera, then cover, knock or blur it.',
    },
    coverage: {
      caption: 'The store plan lays every camera over the floor, half a metre at a time, with fixtures hiding what stands behind them. A planned camera shows how much blind floor it would win back.',
      hint: 'Plan a camera, then drag it.',
    },
    track: {
      caption: 'YOLO11 finds every person and BoT-SORT keeps their ID, even while a fitting-room curtain hides them. A mannequin looks like a person until 240 s of stillness end its track, or an IGNORE zone rules it out.',
      hint: 'Click a shopper to follow them, or draw an IGNORE zone.',
    },
    line: {
      caption: 'A line across the doorway counts every entry and exit. A dead band and confirmation frames stop someone hovering on it from counting again and again, and moving it keeps today’s counts.',
      hint: 'Have someone linger in the doorway, or drag the line.',
    },
    zones: {
      caption: 'Zones time how long each person stays. Loitering is flagged while the person is still there, not afterwards.',
      hint: 'Drag a corner to reshape a zone.',
    },
    heat: {
      caption: 'Where people stood, summed over the day, its five busiest places numbered, and the routes that ended without reaching the till.',
      hint: 'Drag a rail: shoppers re-route and the heat re-forms.',
    },
    parties: {
      caption: 'People who come in within 8 s of each other and stay within 1.5 m for 4 s count as one party, so conversion is measured per visitor and per party.',
    },
    pos: {
      caption: 'Each sale is matched to the shopper at the till by timestamp, not identity, and a busier counter means a less certain match. Time at the till, unattended moments and walkouts come from the same camera.',
      hint: 'Choose how many are at the counter, or send the cashier away.',
    },
    staff: {
      caption: 'Staff are left out of customer counts, by consent kept as an append-only ledger. Activity is where they are and whether they move; "on phone" only when a phone is seen in the hand, and never for appraisal.',
      hint: 'Withdraw a staff member’s consent.',
    },
    security: {
      caption: 'Intrusion, loitering and concealment alerts go to a person to review, each with a clip from 5 s before to 8 s after. Nothing triggers an automatic action.',
      hint: 'Have someone linger in the fitting area, then play the clip.',
    },
    dashboard: {
      caption: 'Events stream over WebSockets to a React dashboard, and a report with what needs attention arrives at 07:00. Batching runs six cameras through one laptop GPU, but not the entrance camera, where it moved 2 of 82 crossings.',
      hint: 'Switch TensorRT on and off, or print the report.',
    },
  },
  'constructsafe': {
    cameras: {
      caption: 'CAM-01 and CAM-02 watch outdoors, CAM-03 the ground floor inside, and CAM-04 the welding bay, labelled High-Risk Zone. Each takes a frame every 2 s in its own mode (Face, PPE, Fall, Fire, PPE+Fall or All), and they start 2 s apart.',
      hint: 'Pick a camera, then switch its mode.',
    },
    ppe: {
      caption: 'Each person found (YOLOv8n, confidence 0.30) is cropped with 15% padding and checked for a hard hat, mask and safety vest (confidence 0.50). Any NO- class, or a required item not seen, makes them unsafe, so a mask turned away from the camera counts as missing. Items are smoothed over 3 frames.',
      hint: 'Take a hard hat or mask off, or turn someone away.',
    },
    faces: {
      caption: 'InsightFace (ArcFace), after CLAHE, matches faces to enrolled workers in the live view: a similarity above 0.35 names them, and anyone else is Unknown. A new worker is enrolled from a photo, and the faces reload without a restart.',
      hint: 'Enrol the new starter at the hut.',
    },
    falls: {
      caption: 'MoveNet Thunder finds 17 keypoints on one person a frame. Four rules score it out of 6: torso over 60° from vertical (+2), shoulders level with hips (+2), a short body in the frame (+1), lying low in it (+1). 4 or more is a fall, raised on a single frame.',
      hint: 'Have someone slip on the ground floor.',
    },
    fire: {
      caption: 'A YOLOv8n fine-tuned on fire and smoke (mAP50 0.861) looks at the whole frame. One frame at 0.6 or more raises FIRE/SMOKE DETECTED, critical.',
      hint: 'Let the sparks catch the bin, then put it out.',
    },
    alerts: {
      caption: 'Each alert type has a 10 s cooldown per camera, not per person. Every alert saves one JPEG with its boxes drawn, uploaded to S3 behind a link that lasts 7 days, and the dashboard shows a card for each person in it.',
      hint: 'Raise two violations back to back, then open the screenshot.',
    },
    playback: {
      caption: 'Each camera’s H.264 goes straight into HLS in 2 s segments, with 12 hours to rewind. A timelapse takes a snapshot every 10 minutes and plays at 24 fps.',
      hint: 'Go back to the fall, step 10 s either way, then GO LIVE.',
    },
    productivity: {
      caption: 'A worker is idle after 120 s moving no more than 5% of their box’s diagonal. The gate camera logs attendance only inside the worker’s shift, and each worker card reads Active, Idle or PPE Violation.',
      hint: 'Have someone stand idle, or clock someone in at the gate.',
    },
    office: {
      caption: 'Each model can be unloaded to save memory: PPE 250 MB, Fall 180 MB, Fire 200 MB, Face 150 MB, as estimated. In an ONNX export benchmark, YOLOv8s ran in 74 ms a frame against 97 ms (1.31×).',
      hint: 'Unload a model, or send a test alert.',
    },
  },
  'finmind': {
    tools: {
      caption: 'FIRE planning, a money health score, a tax wizard, life events, a couples’ planner, a portfolio X-ray and a scam shield all run the same stages: input, memory, calculation, retrieval, context, a local LLM and safety checks. Each stage streams to the app as it finishes. On a measured FIRE plan: 37 ms to calculate, 222 ms to retrieve, 5.3 s for the LLM, 6 ms to check.',
      hint: 'Pick a tool to ask it a question.',
    },
    memory: {
      caption: 'A saved profile loads the person’s age, income, goals and recent questions from SQLite for the model to read, and each answer is filed back afterwards. A guest has no memory.',
      hint: 'Sign in, or stay a guest.',
    },
    engine: {
      caption: 'Every rupee figure comes from a Java engine and versioned rules for the 2025-26 and 2026-27 tax years, each step with its formula: 45 steps in 37 ms for this plan. New regime ₹1,19,340, old ₹3,01,080. The 2026-27 rules carry the Income-tax Act 2025’s section numbers.',
      hint: 'Switch the tax year.',
    },
    library: {
      caption: '113 passages from four Income Tax Department and SEBI documents, one book each. A vector search (bge-m3, similarity 0.52 or more) and a keyword search (SQLite FTS5) find 8 each, and reciprocal-rank fusion keeps 4. Keyword hits alone count only when a section or form is named.',
      hint: 'Ask the library a question.',
    },
    context: {
      caption: 'Four blocks: the rules, what it remembers about you, the calculator’s lines (the slab-by-slab detail left out) and the sources, citable as S1 to S4. The window is 8,192 tokens, so the sources are never cut off.',
      hint: 'Open each folder.',
    },
    scribe: {
      caption: 'qwen3.5:4b runs in Ollama through Spring AI, at temperature 0.2 with thinking off: 51 tokens a second with every layer on the GPU, 16 with Ollama’s default split. Unplug the internet and answers still come. Nothing about you is sent.',
      hint: 'Unplug the internet, or change the GPU split.',
    },
    safety: {
      caption: 'Sources, every ₹ figure traced to the calculator, output structure, no named fund houses, and agreement with the calculator, weighted 25, 40, 15, 10 and 10 into a trust score. A failing answer goes back once, told exactly what was wrong. If it fails again, the calculator’s own explanation is shown.',
      hint: 'Slip a made-up figure into the next answer.',
    },
    languages: {
      caption: 'The model writes in the chosen language but keeps every digit, ₹ figure and section number as the calculator gave it, and the checks run on the translated text. Its wording is weakest in Indian languages; the numbers are guarded.',
      hint: 'Pick a language.',
    },
    montecarlo: {
      caption: 'The plan runs through 1,000 seeded market scenarios (equity σ 18%, debt σ 4%, a glide path from 80% to 30% equity). For this plan, 37% reach the FIRE number at the ₹74,500 a month the calculator asks for.',
      hint: 'Retire earlier or later, or raise inflation.',
    },
  },
};

/** By the piece's id: the whole jar first, then its parts. */
const pieces = {
  'claims-workbench': [
    {
      id: 'jar',
      title: 'The claim file',
      caption:
        'One synthetic claim, from the adjuster’s report to the sealed pack. It is read, checked and settled on one laptop, and the file never leaves it.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'file',
      title: 'Every value cited',
      caption:
        'Local vision models read the file and point each value at the page and line it came from; the viewer lights that line up. A value without one is shown as missing, not guessed.',
    },
    {
      id: 'tape',
      title: 'Settled to the cent',
      caption:
        'The settlement is worked out in exact decimals under a versioned rule set, and every step is kept. When an input changes, the result is marked stale.',
    },
    {
      id: 'levels',
      title: 'Three signatures',
      caption:
        'Three approval levels, each with its own authority limit. The models only read: people make every decision, and every change writes an audit event.',
    },
    {
      id: 'pack',
      title: 'The claim pack',
      caption:
        'Once it is paid and closed, the claim leaves as a PDF report and a pack whose files carry checksums, so a later change to one of them would show.',
    },
  ],
  'athletevision': [
    {
      id: 'jar',
      title: 'The sit-up test',
      caption:
        'The handbook’s ninth test as the app runs it: one phone on a stand films side-on at mat height and counts. Round the mat, the kit of the other tests: a floor tape, two cones and the medicine ball.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'phone',
      title: 'Pose on the phone',
      caption:
        'MediaPipe pose runs on the phone with no network: a Lite model live and a Full model for still frames, both inside the app. Native Android pose through CameraX ran 2.7 to 3.7 times faster than the WebView on a Galaxy A17 5G, and the GPU is kept only if it is at least 15% faster.',
    },
    {
      id: 'count',
      title: 'Counting sit-ups',
      caption:
        'A sit-up counts when the elbows touch the knees, for 45 s. Three fouls refuse one: fingers not clasped behind the neck, pushing off with an elbow, or elbows not back on the mat before the next. A foul drops only that sit-up. The count was exact in all 16 synthetic scenarios.',
    },
    {
      id: 'marks',
      title: 'Marks that hold',
      caption:
        'Tape marks are tapped once, then followed through the phone’s motion sensors and found again in the picture. A turn of more than 0.4° held for 250 ms stops the attempt: a 1° tilt at 3 m would move a reading by about 5 cm.',
    },
    {
      id: 'throw',
      title: 'Medicine ball',
      caption:
        'The ball is followed from the release to its first touch of the ground, read on the floor’s own scale, and the landing frame is shown for the coach to confirm. On synthetic throws it lands within 0.12 m at 30 and 60 fps. The size it looks for follows the athlete’s ball, 2 kg or 1 kg.',
    },
  ],
  'neernaadi': [
    {
      id: 'jar',
      title: 'A street in the monsoon',
      caption:
        'A Chennai street in miniature, cut open to show what the advisor reads: the box drains under both footpaths, one silted with rubbish caught in it, the water main and the sewer. Ten unattended reports stand round the water in the road.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'zone',
      title: 'Red zones',
      caption:
        'Ten or more open reports within 500 m and 6 hours raise an area red zone. It turns orange once the government has responded to most of them and grey when most are resolved, then clears. Three area zones, or 50 open reports, raise a ward.',
    },
    {
      id: 'ticket',
      title: 'A ticket’s life',
      caption:
        'Every report is a public ticket: red while unattended, orange while the government processes it, grey once resolved. Then WhatsApp asks the resident “Is it fixed?”. YES closes it; NO reopens it as red, marked “Resident: not fixed”.',
    },
    {
      id: 'drains',
      title: 'The drain survey',
      // With the glass off the camera comes in on the cut, where the
      // silted drain shows its bottles and leaves.
      view: { zoom: 0.4, pitch: 0.15 },
      caption:
        'The advice reads the city’s drain survey: 19,947 segments, each lined or unlined, covered or open, with its condition, whether water was seen flowing, its obstacles, size and age. Every defect it cites carries its GCC record number.',
    },
    {
      id: 'floods',
      title: 'Past floods',
      caption:
        'The advisor draws on 272 dated, place-named flood reports from the news, across 10 events from 2016 to 2026, each with its link. It may add no figure of its own: a rewrite with a number not in its sources falls back to the template.',
    },
  ],
  'courier': [
    {
      id: 'jar',
      title: 'The counter',
      caption:
        'What the software does at a courier counter: the parcel is weighed and booked, and its receipt prints with the consignment’s barcode. A new receipt feeds out over the last one.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'weigh',
      title: 'Weight to price',
      caption:
        'The destination’s pincode gives its region and the weight finds its slab; past the last slab, every extra unit adds the rate. A concession of up to 10% can come off by default, and the GST inside the total is split into CGST and SGST.',
    },
    {
      id: 'receipt',
      title: 'The receipt',
      caption:
        'An A5 receipt laid out with QuestPDF: the consignment row with its number as a Code 128 barcode, the date, the parcel’s type and weight, both customers, the charges and the total.',
    },
    {
      id: 'track',
      title: 'Tracking',
      caption:
        'Every consignment’s status is fetched from the courier network four times a day, at 10:00, 13:00, 16:00 and 20:00, and the master data every hour. Customers hear of each step by WhatsApp and SMS.',
    },
  ],
  'attendance': [
    {
      id: 'jar',
      title: 'At the door',
      caption:
        'A camera over a doorway, as the system watches one: each person who passes is matched to an enrolled face and logged. The figure is a blank wooden peg: no face is modelled, and none is used.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'camera',
      title: 'Find, then match',
      caption:
        'RetinaFace finds each face in the frame at 640 × 640, keeping those it is at least 0.7 sure of. ArcFace turns each into an embedding, and a cosine similarity above 0.4 with an enrolled one names the person.',
    },
    {
      id: 'cooldown',
      title: 'Sixty seconds',
      // With the glass off the camera looks down on the ring round the
      // figure's feet, far enough back to keep the figure in.
      view: { zoom: 0.8, pitch: 0.4 },
      caption:
        'A sighting is a check-in and the next one a check-out. For 60 s after a sighting the same person is not logged again, so standing in frame counts once: the ring round the figure fills a mark a second.',
    },
    {
      id: 'log',
      title: 'The log',
      caption:
        'The day exports to Excel as two sheets: Working_Hours_Summary, with each person’s hours, and Detailed_InOut_Log, with every check-in and check-out. Enrolment and monitoring sit behind a JWT-secured FastAPI app.',
    },
  ],
  'indoor-tracking': [
    {
      id: 'jar',
      title: 'A crate on the plan',
      caption:
        'A floor plan with three anchors and a crate carrying a BLE tag, doing one lap of the rooms. Each anchor’s range circle is as wide as the crate is far, so the three meet where the crate is.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'ranges',
      title: 'Trilateration',
      caption:
        'The tag and the three anchors talk over Bluetooth Low Energy, and the signal’s strength (RSSI) says roughly how far apart they are. Three distances meet in one place: RSSI trilateration, indoors where GPS cannot reach.',
    },
    {
      id: 'track',
      title: 'Kalman smoothing',
      caption:
        'Signal strength is noisy, so raw fixes scatter round the route. A Kalman filter smooths them into a track that holds to about 3 metres: the disc round the crate, as wide as the scale bar.',
    },
    {
      id: 'gateway',
      title: 'Live on the plan',
      // With the glass off the camera comes in on the board atop the mast
      // (the readings climb to it), looking down on the arcs a little.
      view: { zoom: 0.45, pitch: 0.3 },
      caption:
        'Readings come in over MQTT, and positions reach the floor plan live over WebSocket, for assets and people indoors.',
    },
  ],
  'observex': [
    {
      id: 'jar',
      title: 'The front door at night',
      caption:
        'A house front after dark, watched by the camera on its wall. A figure with a covered face waits by the door with a knife held low, a scooter stands at the gate, and the alert has reached the phone on its stand. Behind the wall sits the dashboard.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'camera',
      title: 'One camera, every check',
      caption:
        'Each RTSP camera gets two threads: one keeps the newest frame, the other runs the checks, at most twice a second. A 160 × 120 motion test skips the heavy models while nothing moves, though they still run every 5 s, and a frame darker than 60 of 255 is brightened with CLAHE first.',
      // The dot is on the camera, high on the wall: aimed down the wall,
      // so its view reaches the porch and the figure it watches.
      view: { zoom: 0.42, drop: 0.12 },
    },
    {
      id: 'masked',
      title: 'A covered face',
      caption:
        'A person YOLO finds with no clear face in the box is a critical alert, saved with a snapshot. Whether a face is covered is three checks in turn: a YOLO mask detector, a ViT classifier on every fifth face, and a skin and edge test of the lower face that can overrule both. The ring at the feet is loitering: 20 s near the door raises an alert, 40 s a critical one.',
      // The dot is over the label: aimed at the figure's middle, the
      // ring at its feet in the frame.
      view: { zoom: 0.38, drop: 0.18 },
    },
    {
      id: 'weapon',
      title: 'Two models for a weapon',
      caption:
        'YOLOv12m fine-tuned for 30 epochs on 9,523 labelled images in 14 classes, from knives to rifles: 0.744 mAP50 on the dataset’s 1,906 validation images. The stock model adds knives and scissors, and its box is dropped where it overlaps a custom one by more than 0.3. Weapons are looked for at least every 0.9 s, motion or not.',
      // In close on the knife, held low by the hip.
      view: { zoom: 0.27, drop: 0.06 },
    },
    {
      id: 'plate',
      title: 'Reading the plate',
      caption:
        'A plate is found by its shape, a four to six sided outline 1.8 to 6 times as wide as it is tall, then read with EasyOCR and kept at four characters or more. Each read is checked against the owner’s allowed and flagged plates: green, red, or amber when unknown. A flagged plate is an alert, and the same plate is logged once a minute.',
      // In close on the plate and its label.
      view: { zoom: 0.28, drop: 0.05 },
    },
    {
      id: 'alert',
      title: 'The text and the SOS',
      caption:
        'Every alert goes out as a Twilio text written for its kind, at most once every 15 s for the same alert; a masked person’s carries its snapshot when the app has a public address. The SOS button calls every emergency and neighbour number with a spoken message, at most once a minute, and sounds a 45 s siren on the dashboard.',
      // The dot is over the phone: aimed at its screen, close enough to
      // read the text.
      view: { zoom: 0.24, drop: 0.1 },
    },
    {
      id: 'dashboard',
      title: 'The dashboard',
      caption:
        'Six tabs on 29 Flask routes: live cameras with their boxes redrawn every 250 ms, alerts with CSV and JSON export and false-positive marking, people, vehicles, settings and per-camera metrics. Known faces are matched by ArcFace at cosine 0.45, and a stranger keeps an ID for 30 min. Home mode hides strangers’ boxes; weapons and covered faces show in both modes.',
      // Round the back, in close on the monitor (its dot over the
      // frame), looking a little less down, over the chair.
      view: { zoom: 0.2, pitch: -0.08, drop: 0.08 },
    },
  ],
  'kps-cleano': [
    {
      id: 'jar',
      title: 'A doorstep and its kit',
      caption:
        'The storefront’s own product models in a crate on a red-oxide doorstep, with a sikku kolam drawn on the step. Soap bubbles rise from the scrubber’s suds.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'kit',
      title: 'The doorstep kit',
      caption:
        'On the storefront’s 3D doorstep the visitor cleans in the order professionals use, top to bottom and dry before wet, one product to a job. All nine make a doorstep kit: ₹1,035, over the free-delivery line.',
    },
    {
      id: 'clean',
      title: 'Clean by hand',
      caption:
        'The mess clears only where a tool goes: leaves and dust are particles pushed off the edge, and cobwebs, dust, grime and water are masks wiped away where it passes. Mop before sweeping and it says “Sweep first: wet dust turns to mud”.',
    },
    {
      id: 'kolam',
      title: 'The kolam',
      caption:
        'The last job is the reward: hold, and the kolam draws itself on the damp floor. The order-placed page plays the same kolam as a clip rendered in Cycles.',
    },
    {
      id: 'site',
      title: 'The storefront',
      caption:
        '165 products across 11 ranges on 415 static pages, every one with an English and a Tamil twin, and 68 KB of gzipped JavaScript across the whole site.',
    },
  ],
  'adraf': [
    {
      id: 'jar',
      title: 'A head under the scanner',
      caption:
        'A milliner’s head form with no face, split down the middle: one half glazed porcelain, the other the same shape taken apart into voxels, a few lit where the checks found something. A scan ring travels up and down it.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'landmarks',
      title: 'Landmark geometry',
      caption:
        'The first of three independent signals: facial landmark analysis catches geometric inconsistency in a face. Faces are found and tracked in real time with MTCNN and dlib.',
    },
    {
      id: 'temporal',
      title: 'Frame to frame',
      caption:
        'The second: a temporal module looks for the frame-to-frame instability that generated video struggles to hide.',
    },
    {
      id: 'cnn',
      title: 'A CNN',
      caption:
        'The third: a CNN classifier catches the compression and lighting artefacts specific to synthesis. It was trained across two benchmarks, FaceForensics++ and Celeb-DF, and the pipeline is served through a Flask REST API.',
    },
  ],
  'airdraw': [
    {
      id: 'jar',
      title: 'Drawing in the air',
      caption:
        'A wooden artist’s hand in the drawing pose, index finger up. Its 21 landmarks are the dots on its joints, joined as MediaPipe joins them, and the star it has drawn hangs in the air in the app’s brush colour.',
      hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
    },
    {
      id: 'hand',
      title: 'Three gestures',
      caption:
        'MediaPipe finds the hand’s 21 landmarks in every frame of a 30 FPS feed. Index finger up draws, an open palm erases, and a pinch zooms: fingertips closer than 18% of the hand’s diagonal, and never less than 25 px.',
    },
    {
      id: 'stroke',
      title: 'Smooth strokes',
      caption:
        'Each point is eased toward the last: 60% where the pen was, 40% where the finger is now (POSITION_SMOOTHING 0.6). The brush runs from 1 to 50 px and the eraser from 10 to 100 px.',
      // The dot sits on the star's top point: aimed at the star's middle
      // (its radius, 0.15, below), the fingertip that drew it beside it.
      view: { zoom: 0.55, pitch: 0.05, drop: 0.14 },
    },
    {
      id: 'bridge',
      title: 'The C++ bridge',
      caption:
        'Two C++ bridges built with Bazel, one for frames and one for landmarks, talk to the app over TCP, and Flask-SocketIO carries the result to the page. Gesture processing takes about 33 ms.',
      // The bridge is the rod the hand stands on: aimed up it (0.2 above
      // the dot on the base), from far enough back that the whole hand
      // stands below the button at the top.
      view: { zoom: 0.62, pitch: 0.05, drop: -0.2 },
    },
  ],
};

for (const p of projects) {
  for (const c of p.scene3d?.chapters ?? []) Object.assign(c, scenes[p.scene3d.id]?.[c.id]);
  if (p.piece && pieces[p.piece.id]) p.piece.chapters = pieces[p.piece.id];
}

export { projects };
