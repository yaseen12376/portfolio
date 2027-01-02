/**
 * Project content: everything the home page shows. Each case study's long-form
 * copy (overview, problem, solution, implementation, outcomes, limitations)
 * lives in case-copy.js under the same id, a chunk of its own.
 *
 * Facts here come from the repositories themselves (code, git history and their
 * own docs), not from memory. Numbers are quoted only where the repo measured
 * them. Retail Analytics' figures are from Buttons/docs/ACCURACY.md; the
 * ConstructSafe ONNX figure is from ppe-detection/benchmark_results.txt.
 *
 * Field notes:
 * - `tier` places the project in the exhibition: 'stage' (a diorama on its own
 *   full-height stage), 'large' or 'small' (a tile on the collection shelf).
 * - `kind` is what the project is, in two or three words: the catalogue and
 *   the résumé print it.
 * - `period` is optional: the months the work ran, from git history, as
 *   { from: 'YYYY-MM', to: 'YYYY-MM' }. The résumé prints it; without it the
 *   résumé falls back to `year`.
 * - `piece` names the project's model under glass (scripts/blender/pieces/,
 *   built into public/pieces/<id>/ by `npm run build:pieces`).
 * - What a model's chapters say (their captions and hints, and all there is of
 *   a jar's) is in chapters.js: only an open case study, or a live model, needs it.
 * - `metrics` render as display figures. The first two appear on cards; the
 *   detail view shows all of them. A value of 'TODO_' is skipped everywhere.
 * - `poster` is a diorama's Cycles still (public/3d/<id>/). A project without
 *   a diorama has a `piece` instead; with neither it gets a typographic frame.
 * - `repo` is only set for repositories that return 200 to a logged-out
 *   visitor. `private: true` shows a "Private repository" note instead.
 * - `num` is derived from array order below; do not set it by hand.
 * - `hidden: true` takes a project off the site and the résumé (no card, no
 *   case study page, no experience link) while keeping its entry here. Delete
 *   the flag to bring it back, then run `npm run gen:resume`.
 * - No em or en dashes in any string here. The renderers escape everything.
 */
const allProjects = [
  {
    id: 'retail-analytics',
    tier: 'stage',
    kind: 'Computer vision',
    title: 'Retail Analytics Platform',
    short:
      'Footfall and shopper-behaviour analytics for a clothing franchise, built on the CCTV cameras its stores already have.',
    blurb: 'Footfall and behaviour analytics on a clothing store’s own CCTV.',
    tags: ['YOLO11', 'TensorRT', 'FastAPI', 'React'],
    detail: {
      problem: 'A store knows what sold, not how people moved through it.',
      built: 'YOLO11 detection and tracking, zones and dwell time, a POS matcher, a live dashboard.',
      result: '2.4× faster after TensorRT, six cameras batched through one laptop GPU.',
    },
    year: '2026',
    role: 'Solo project',
    team: 'Designed, built and benchmarked alone',
    status: 'In active development',
    private: true,
    // The diorama's own Cycles still (the live scene fades in over it).
    poster: '/3d/retail-analytics/poster.webp',
    metrics: [
      { value: '2.4×', label: 'faster inference after TensorRT export, counts unchanged' },
      { value: '6', label: 'camera streams batched through one model' },
      { value: '143 FPS', label: 'aggregate throughput on a laptop RTX 3050 Ti' },
      { value: '+8.1%', label: 'track churn from ReID, so it was measured and rejected' },
    ],
    techStack: [
      'Python', 'YOLO11', 'BoT-SORT', 'ByteTrack', 'InsightFace', 'TensorRT', 'OpenCV',
      'FastAPI', 'WebSockets', 'React', 'Recharts', 'PostgreSQL', 'TimescaleDB', 'SQLite',
      'Docker', 'GitHub Actions', 'pytest',
    ],
    // The diorama: one chapter per real feature (Buttons/README.md and docs/),
    // numbers only from the metrics and limitations on this page.
    scene3d: {
      id: 'retail-analytics',
      still: true,
      tour: ['track', 'line', 'heat'],
      chapters: [
        { id: 'cameras', title: 'Six camera roles' },
        { id: 'coverage', title: 'Coverage and blind spots' },
        { id: 'track', title: 'Detect and track', brief: 'Tracking' },
        { id: 'line', title: 'Line counting', brief: 'Counting' },
        { id: 'zones', title: 'Zones and dwell' },
        { id: 'heat', title: 'Heatmap and journeys', brief: 'Heatmap' },
        { id: 'parties', title: 'Shopping parties' },
        { id: 'pos', title: 'Till and POS' },
        { id: 'staff', title: 'Staff and consent' },
        { id: 'security', title: 'Security review' },
        { id: 'dashboard', title: 'Live dashboard' },
      ],
    },
  },

  {
    id: 'constructsafe',
    tier: 'stage',
    kind: 'Computer vision',
    title: 'ConstructSafe: AI Site Safety Platform',
    short:
      'Construction-site monitoring that flags missing PPE, falls, fire and smoke as they happen, and matches faces to workers in the live view.',
    blurb: 'PPE, falls, fire and faces, each site camera in its own mode.',
    tags: ['YOLOv8', 'MoveNet', 'ONNX Runtime', 'InsightFace'],
    detail: {
      problem: 'Supervisors cannot watch every camera, and a helmet detector cannot say who is at risk.',
      built: 'Four detectors in one pipeline, matching faces to workers in the live view and filing the evidence.',
      result: '1.31× faster in an ONNX export benchmark, and the most commits on the team.',
    },
    year: '2026',
    role: 'Detection engine lead',
    team: 'Team of 7 at Ethical Intelligence Technologies',
    private: true,
    // The diorama's own Cycles still (the live scene fades in over it).
    poster: '/3d/constructsafe/poster.webp',
    metrics: [
      { value: '1.31×', label: 'faster in an ONNX export benchmark (YOLOv8s, 97 to 74 ms a frame)' },
      { value: '10', label: 'PPE classes, with a safe or unsafe state per worker' },
      { value: '4', label: 'detectors in one pipeline: PPE, falls, fire and smoke, faces' },
      { value: '40', label: 'commits to the detection engine, the most on the team' },
    ],
    techStack: [
      'Python', 'YOLOv8', 'MoveNet', 'InsightFace', 'ONNX Runtime', 'CUDA', 'OpenCV',
      'Flask-SocketIO', 'React', 'TypeScript', 'PostgreSQL', 'AWS S3', 'HLS',
    ],
    // The diorama: one chapter per real feature of the product
    // (construct_safe/backend/detection_system: app.py and config.py), every
    // number the code's own.
    scene3d: {
      id: 'constructsafe',
      still: true,
      tour: ['ppe', 'falls', 'fire'],
      chapters: [
        { id: 'cameras', title: 'Four cameras, one mode each' },
        { id: 'ppe', title: 'PPE check' },
        { id: 'faces', title: 'Who is it' },
        { id: 'falls', title: 'Falls' },
        { id: 'fire', title: 'Fire and smoke' },
        { id: 'alerts', title: 'Alerts and evidence' },
        { id: 'playback', title: 'Recording and playback' },
        { id: 'productivity', title: 'Productivity and attendance' },
        { id: 'office', title: 'Site office' },
      ],
    },
  },

  {
    id: 'finmind',
    tier: 'stage',
    kind: 'Local LLM assistant',
    title: 'FinMind: AI Money Mentor',
    short:
      'A personal-finance mentor for Indian savers where every rupee figure comes from a calculation engine, and a local LLM only explains it.',
    blurb: 'Money advice where the LLM explains the numbers and never makes them up.',
    tags: ['Spring AI', 'Ollama', 'Qdrant', 'React 19'],
    detail: {
      problem: 'A chatbot that invents a tax figure is worse than no advice at all.',
      built: 'A rules-driven Java engine, hybrid retrieval over official documents, a local LLM and a safety layer.',
      result: '8 of 8 on retrieval and on answer accuracy in the seed evaluation, every figure traced to the engine.',
    },
    year: '2026',
    role: 'Backend and AI pipeline',
    team: 'Hackathon team project',
    // The public repository's history holds API keys, so it is not linked.
    poster: '/3d/finmind/poster.webp',
    scene3d: {
      id: 'finmind',
      still: true,
      tour: ['tools', 'safety', 'montecarlo'],
      chapters: [
        { id: 'tools', title: 'Seven tools, one pipeline', brief: 'Seven tools' },
        { id: 'memory', title: 'It remembers you' },
        { id: 'engine', title: 'A calculator makes the numbers' },
        { id: 'library', title: 'Official sources' },
        { id: 'context', title: 'What the model reads' },
        { id: 'scribe', title: 'A model on this machine' },
        { id: 'safety', title: 'Five checks before it’s shown', brief: 'Five checks' },
        { id: 'languages', title: 'English, Hindi, Telugu, Tamil' },
        { id: 'montecarlo', title: '1,000 futures' },
      ],
    },
    metrics: [
      { value: '5', label: 'safety checks on every answer before it is shown' },
      { value: '8/8', label: 'retrieval and answer accuracy on the seed evaluation set' },
      { value: '7', label: 'money tools on one advice pipeline' },
      { value: '37 ms', label: 'for 45 calculation steps, while the LLM takes 5.3 s to explain them' },
    ],
    techStack: [
      'Java 21', 'Spring Boot 4', 'Spring AI', 'Ollama', 'Qwen 3.5', 'Qdrant', 'SQLite FTS5',
      'React 19', 'Vite', 'Tailwind CSS', 'Framer Motion', 'Recharts', 'Server-sent events', 'JUnit',
    ],
  },

  // Facts from the repo's README and HANDOFF.md (its evaluation tables). The
  // client is not named anywhere on this site, and every figure is from the
  // demo build's synthetic documents. Never quote: production use, accuracy
  // on real claims, fraud findings, savings, or an approved methodology.
  {
    id: 'claims-workbench',
    tier: 'large',
    kind: 'Document AI',
    title: 'Property Claim Review & Settlement Workbench',
    short:
      'A claims workbench that reads a commercial property claim file with local vision models, checks it with rules, and takes it to a signed-off settlement, all on one laptop.',
    blurb: 'A property claim file read, checked and settled on one laptop.',
    tags: ['FastAPI', 'React 19', 'Ollama', 'SQLite'],
    detail: {
      problem: 'A claim file is PDFs, scans, photos and invoices that someone has to read line by line.',
      built: 'Local vision models that cite every value, rule checks, and an exact-decimal settlement behind a three-level approval chain.',
      result: 'Field accuracy 0.987 on its synthetic evaluation set, at 16.1 s a page instead of 69.1.',
    },
    year: '2026',
    period: { from: '2026-11', to: '2026-11' },
    role: 'Engineer, full build',
    team: 'Two people: a colleague ran the client engagement, I built the software',
    status: 'Demo build on synthetic claims',
    private: true,
    piece: { id: 'claims-workbench' },
    metrics: [
      { value: '0.987', label: 'field accuracy on the synthetic evaluation set, each value checked against the line it cites' },
      { value: '16.1 s', label: 'a page for extraction on a 4 GB laptop GPU, down from 69.1 s' },
      { value: '3', label: 'approval levels, each with its own authority limit' },
      { value: '109', label: 'automated tests' },
    ],
    techStack: [
      'Python', 'FastAPI', 'SQLAlchemy', 'SQLite', 'PyMuPDF', 'RapidOCR', 'ONNX Runtime', 'Ollama', 'Qwen 3.5',
      'ReportLab', 'React 19', 'TypeScript', 'TanStack Query', 'Tailwind CSS 4', 'Vite', 'pytest',
    ],
  },

  // Facts from the repo's README, TEST_BATTERY_STATUS.md and docs/native-pose.md.
  // The accuracy figures are from synthetic sequences and are always labelled
  // so. The event's name and result are not in the repo, so neither is here.
  {
    id: 'athletevision',
    tier: 'large',
    kind: 'On-device pose',
    title: 'AthleteVision: Fitness Tests on One Phone',
    short:
      'The SAI fitness test battery on one phone with no internet: the camera measures eight of the ten tests with on-device pose tracking.',
    blurb: 'A ten-test fitness battery, measured offline by one phone.',
    tags: ['MediaPipe', 'Capacitor 8', 'Next.js 15', 'CameraX'],
    detail: {
      problem: 'Ten fitness tests to measure and record, with one phone and no internet.',
      built: 'An analyzer per test on MediaPipe pose, tape marks that follow the phone, and a native Android pose path.',
      result: 'Pose runs 2.7 to 3.7 times faster natively than in the WebView on a budget phone.',
    },
    year: '2026',
    period: { from: '2026-11', to: '2026-11' },
    role: 'Vision and measurement engineer',
    team: 'Team of three. My part: the test analyzers, the capture stack and native Android pose',
    status: 'Hackathon build, tested on Android',
    private: true,
    piece: { id: 'athletevision' },
    metrics: [
      { value: '8 of 10', label: 'tests measured by the camera; the coach types or times the other two' },
      { value: '2.7×', label: 'to 3.7× faster pose on native Android than in the WebView, on a Galaxy A17 5G' },
      { value: '±0.6 cm', label: 'height on synthetic sequences, not yet on athletes' },
      { value: '0', label: 'network calls: both pose models ship inside the app' },
    ],
    techStack: ['TypeScript', 'Next.js 15', 'React 19', 'Capacitor 8', 'MediaPipe', 'Java', 'CameraX', 'Android', 'IndexedDB'],
  },

  // Facts from the repo's PRD.md, docs/HANDOFF.md, docs/research/ground-truth.md,
  // docs/handoff/local-ai.md, the pipeline's DATA_REPORT.md and app/lib/ai/; the
  // event's name from pitch/DECK_CONTENT.md (its result is in no file).
  // Credit by part, from the commit history: the data pipeline, the advisor's
  // evidence, template and guards, local AI and the Blender work are the
  // owner's; the app screens, the officials' desk, WhatsApp, Telegram, tickets
  // and red zones are teammates'. The web app was renamed Aroli late in the
  // event; the docs and the pitch say NeerNaadi. Never quote: an event result,
  // real complaint counts (the app's tickets are seeded demo data), how precise
  // the team's geocoded cases are, or the local AI worker as run end to end.
  {
    id: 'neernaadi',
    tier: 'large',
    kind: 'Civic AI',
    title: 'NeerNaadi: Water & Flood Report Network',
    short:
      'An open map of Chennai where every flood or water complaint is a public ticket, ten in one place raise a red zone, and an AI advisor cites past floods and the drain survey to say what to fix first.',
    blurb: 'Flood complaints as public tickets, and an advisor that cites its sources.',
    tags: ['GeoPandas', 'Convex', 'Ollama', 'Blender'],
    detail: {
      problem: 'Flood complaints go to separate helplines, so nobody sees one street going under all at once.',
      built: 'A data pipeline over the city’s drain survey and news from ten floods, and an advisor that cites only what it was given.',
      result: 'On the benchmark red-zone card, both local models passed every guard and invented no number.',
    },
    year: '2026',
    period: { from: '2026-11', to: '2026-11' },
    role: 'Data, AI advisor and 3D',
    team: 'Hackathon team. My part: the data pipeline, the AI advisor and the 3D',
    status: 'Hackathon build, seeded with demo tickets',
    private: true,
    piece: { id: 'neernaadi' },
    metrics: [
      { value: '272', label: 'dated, place-named flood reports from the news across 10 events, 2016 to 2026, each with its link' },
      { value: '19,947', label: 'surveyed drain segments behind the advice, each defect cited by its GCC record number' },
      { value: '10', label: 'open reports within 500 m in one 6 hour window raise an area red zone' },
      { value: '0', label: 'figures a model may add: a rewrite with a number not in its sources falls back to the template' },
    ],
    techStack: [
      'Python', 'GeoPandas', 'H3', 'scikit-learn', 'TypeScript', 'Next.js 16', 'React 19', 'Convex', 'MapLibre GL',
      'Ollama', 'Qwen 3.5', 'Gemma 4', 'Gemini', 'Twilio', 'Blender', 'Cycles', 'Playwright',
    ],
  },

  // Facts from the repo's README, CLAUDE.md, AI_USAGE.md and docs/handoff/.
  // Credits are by role only: no student is named, here or anywhere on the
  // site. Never quote a result, a submission, a team name or NASA's backing.
  {
    id: 'mission-builder-3d',
    tier: 'large',
    kind: 'Browser game',
    title: 'Mission Builder 3D: Mars Lander Game',
    short:
      'A browser game for the NASA Space Apps Challenge 2026: design a Mars lander, pass six launch checks and keep it alive for 20 sols of dust, storms and slow radio signals.',
    blurb: 'Design a Mars lander, then keep it alive for 20 sols.',
    tags: ['three.js', 'Vite', 'Vitest', 'Blender'],
    detail: {
      problem: 'Dust, power and a radio that answers minutes late, for players of about 9 to 15.',
      built: 'A pure rules engine under 281 tests, a three.js world, and a lander modelled by script in Blender.',
      result: 'The real distance to Mars gives a 10 min 57 s signal delay, played as 11 seconds.',
    },
    year: '2026',
    period: { from: '2026-11', to: '2026-11' },
    role: 'Technical lead',
    team: 'Team of four: two adults and two school students',
    status: 'Student project, not endorsed by NASA',
    private: true,
    piece: {
      id: 'mission-builder-3d',
      // The live jar's chapters (its case study): the whole jar, then one for
      // each spot its export marks (scripts/blender/pieces/<id>.py spots()).
      chapters: [
        {
          id: 'jar',
          title: 'The lander',
          caption:
            'The game’s own lander model, on a patch of Mars with the Earth hanging overhead. Beads of light climb from its dish toward home.',
          hint: 'Drag to turn it. Tap the glass to lift it off, then tap a part.',
        },
        {
          id: 'checks',
          title: 'Launch checks',
          caption:
            'Before launch a design must pass six checks: rocket, instruments, mass, budget, power and antenna. A check that fails says what to change.',
        },
        {
          id: 'dust',
          title: 'Dust',
          // With the glass off the camera comes in over the array (a quarter of
          // the home distance, looking down more), to watch its brush sweep.
          view: { zoom: 0.24, pitch: 0.5 },
          caption:
            'In the game dust settles on the solar arrays at 3% a sol (sped up, and labelled ASSUMED) and a storm adds 25%. The cleaner starts above 30%, sweeps down to 5% and costs 150 Wh. Three sols in a row on an empty battery and the mission is lost.',
        },
        {
          id: 'signal',
          title: 'Radio delay',
          caption:
            'On 15 Nov 2026 Mars is 196,860,092 km away (NASA/JPL Horizons), so a signal takes 10 min 57 s to arrive. The game plays it as 11 seconds: one for each bead on the model.',
        },
        {
          id: 'tag',
          title: 'Rules engine',
          caption:
            'The rules are a pure engine under 281 unit tests, with no 3D or page code in it. Every number in the game carries one of four labels: NASA, CALC, GAME or ASSUMED.',
        },
      ],
    },
    metrics: [
      { value: '281', label: 'unit tests on a rules engine with no 3D or page code in it' },
      { value: '10:57', label: 'minutes of real signal delay to Mars on 15 Nov 2026, played as 11 seconds' },
      { value: '20', label: 'sols to survive: dust, cleaning, power, battery and science' },
      { value: '4', label: 'labels, one on every number: NASA, calculated, game or assumed' },
    ],
    techStack: ['JavaScript', 'three.js', 'Vite', 'Vitest', 'Blender', 'Python'],
  },

  {
    id: 'courier',
    tier: 'large',
    kind: 'Client software',
    title: 'Courier Management System',
    short:
      'Booking, billing and tracking software built for a courier franchise, with WhatsApp and SMS updates and printed PDF receipts.',
    blurb: 'Booking, billing and tracking for a courier franchise.',
    tags: ['ASP.NET Core 8', 'EF Core', 'SQL Server', 'WhatsApp API'],
    detail: {
      problem: 'Bookings sat in a legacy database with no modern front end.',
      built: 'An ASP.NET Core 8 app: receipts, barcodes, WhatsApp and SMS, legacy sync.',
      result: '16 controllers over 18 services, syncing with the courier network four times a day.',
    },
    year: '2026',
    role: 'Main developer',
    team: 'Client project for a courier franchise in Tamil Nadu',
    private: true,
    piece: { id: 'courier' },
    metrics: [
      { value: '16', label: 'MVC controllers over 18 services' },
      { value: '4×', label: 'daily background sync with the courier network' },
      { value: '5', label: 'failed logins before lockout, plus rate limiting' },
      { value: '21k', label: 'lines of C# and Razor' },
    ],
    techStack: [
      'C#', 'ASP.NET Core 8', 'Razor', 'EF Core', 'SQLite', 'SQL Server', 'ASP.NET Identity',
      'QuestPDF', 'ZXing', 'ClosedXML', 'WhatsApp Cloud API', 'MSG91', 'Tesseract.js',
    ],
  },

  {
    id: 'attendance',
    tier: 'large',
    kind: 'Face recognition',
    title: 'Automated Attendance System',
    short:
      'Face recognition attendance running on live CCTV: each sighting is matched to an enrolled face, logged as a check-in or a check-out, and exported to Excel.',
    blurb: 'Attendance taken from live CCTV, with no queue at the door.',
    tags: ['InsightFace', 'ArcFace', 'FastAPI', 'RTSP'],
    detail: {
      problem: 'Manual attendance is slow, and a proxy sign-in defeats it entirely.',
      built: 'ArcFace embeddings over a live RTSP stream, behind a JWT-secured FastAPI app.',
      result: 'Check-ins and check-outs logged per person, with working hours exported to Excel.',
    },
    year: '2025',
    role: 'Co-developer',
    team: 'Built with one teammate at Ethical Intelligence Technologies',
    // The repository is public, but it is not linked from here until it has
    // been cleaned up (docs/dioramas-handoff.md, "Needs the owner").
    private: true,
    piece: { id: 'attendance' },
    metrics: [
      { value: '60 s', label: 'cooldown, so someone standing in frame is logged once' },
      { value: '0.4', label: 'cosine-similarity threshold on ArcFace embeddings' },
      { value: 'JWT', label: 'authenticated FastAPI app for enrolment and monitoring' },
      { value: 'TODO_', label: 'Recognition accuracy % on your enrolled set' },
    ],
    techStack: ['Python', 'InsightFace', 'ArcFace', 'OpenCV', 'FastAPI', 'JWT', 'NumPy', 'Pandas', 'openpyxl'],
  },

  {
    id: 'indoor-tracking',
    tier: 'large',
    kind: 'Indoor positioning',
    title: 'Indoor Tracking System',
    short:
      'BLE and MQTT indoor positioning for real-time asset and personnel tracking where GPS cannot reach, accurate to roughly 3 metres.',
    blurb: 'Indoor positioning to roughly 3 metres, where GPS cannot reach.',
    tags: ['BLE', 'MQTT', 'ESP32', 'Python'],
    detail: {
      problem: 'GPS fails indoors, which is exactly where the tracking is wanted.',
      built: 'A BLE beacon mesh, RSSI trilateration with Kalman filtering, MQTT ingestion.',
      result: 'Live positions drawn on a floor plan, accurate to about 3 metres.',
    },
    year: '2025',
    role: 'Internship project',
    team: 'Ethical Intelligence Technologies',
    piece: { id: 'indoor-tracking' },
    metrics: [
      { value: '±3 m', label: 'Positioning accuracy' },
      { value: 'BLE', label: 'RSSI trilateration' },
      { value: 'Kalman', label: 'Noise filtering' },
      { value: 'TODO_', label: 'Number of beacons deployed' },
    ],
    techStack: ['BLE Beacons', 'ESP32', 'MQTT', 'Python', 'Node.js', 'WebSocket', 'Kalman Filter'],
  },

  // Facts from the app's own repo: stream_rtsp.py, static/app.js,
  // templates/index.html, train_weapon_model.py and the training run's
  // results.csv (the shipped weights are its best epoch, 27, by md5).
  // The weapon figures are the dataset's validation split, never accuracy on
  // real footage. The repo is private and holds keys and photos of people:
  // never link it, and never use its known_faces or snapshots.
  {
    id: 'observex',
    tier: 'large',
    kind: 'Home security',
    title: 'ObserveX: Home Threat Detection',
    short:
      'A home security system on RTSP cameras: it looks for weapons, covered faces, strangers, loiterers and flagged plates, and texts the owner while it happens.',
    blurb: 'Home cameras that spot weapons and covered faces, then text you.',
    tags: ['YOLOv12', 'InsightFace', 'Flask', 'Twilio'],
    detail: {
      problem: 'Home CCTV records a break-in for later; nobody hears about it while it happens.',
      built: 'A Flask app that checks every RTSP camera for weapons, covered faces, strangers, loiterers and plates.',
      result: 'The owner gets a text naming the camera and the threat, and one button calls for help.',
    },
    year: '2026',
    period: { from: '2026-04', to: '2026-05' },
    role: 'Solo project',
    team: 'Designed, built and trained alone',
    status: 'Working prototype',
    private: true,
    piece: { id: 'observex' },
    metrics: [
      { value: '0.744', label: 'mAP50 of the weapon model on the dataset’s 1,906 validation images' },
      { value: '9,523', label: 'labelled images it was fine-tuned on, in 14 weapon classes' },
      { value: '12', label: 'kinds of alert, each sent to the owner as a text' },
      { value: '29', label: 'Flask routes behind a six-tab dashboard' },
    ],
    techStack: [
      'Python', 'OpenCV', 'PyTorch', 'Ultralytics YOLO', 'ONNX Runtime', 'CUDA', 'InsightFace',
      'Hugging Face Transformers', 'EasyOCR', 'Flask', 'Waitress', 'Twilio', 'JavaScript', 'Web Audio API',
    ],
  },

  {
    id: 'kps-cleano',
    tier: 'small',
    kind: 'Storefront',
    title: 'KPS Clean-O: Bilingual Storefront',
    short:
      'An English and Tamil storefront for a cleaning-products brand: 165 products on 415 static pages, and a 3D doorstep you clean with the products.',
    blurb: 'An English and Tamil storefront, with a 3D doorstep to clean.',
    tags: ['Astro 7', 'Tailwind CSS 4', 'three.js', 'Blender'],
    detail: {
      problem: 'A local brand’s catalogue needed to read as well in Tamil as in English.',
      built: 'A static Astro site rebuilt from the live catalogue, with cut-out product photos and a real-time 3D scene.',
      result: '415 pages, 68 KB of JavaScript across the whole site, and 125 automated checks.',
    },
    year: '2026',
    role: 'Solo project',
    status: 'Redesign concept',
    private: true,
    piece: { id: 'kps-cleano' },
    metrics: [
      { value: '165', label: 'products across 11 ranges, rebuilt from the live catalogue' },
      { value: '415', label: 'static pages, every one with an English and a Tamil twin' },
      { value: '449', label: 'interface strings in both languages' },
      { value: '68 KB', label: 'of gzipped JavaScript across the whole site' },
    ],
    techStack: [
      'Astro 7', 'TypeScript', 'Tailwind CSS 4', 'nanostores', 'GSAP', 'Lenis', 'three.js',
      'Blender', 'Cycles', 'rembg', 'OpenCV', 'Playwright',
    ],
  },

  {
    id: 'adraf',
    tier: 'small',
    kind: 'Deepfake detection',
    title: 'ADRAF: Deepfake Authentication',
    short:
      'Multi-stage deepfake detection combining facial landmark analysis, temporal consistency checking and CNN classification.',
    blurb: 'Deepfake detection from artefacts a viewer cannot see.',
    tags: ['TensorFlow', 'OpenCV', 'Flask', 'Deep Learning'],
    detail: {
      problem: 'Deepfake generation has outpaced anyone’s ability to spot it by eye.',
      built: 'Landmark geometry, temporal consistency and a CNN classifier, stacked together.',
      result: 'Trained across FaceForensics++ and Celeb-DF, served through a Flask API.',
    },
    year: '2025',
    piece: { id: 'adraf' },
    metrics: [
      { value: '2', label: 'Benchmark datasets' },
      { value: '3', label: 'Independent detection signals' },
      { value: 'TODO_', label: 'Accuracy on FaceForensics++' },
      { value: 'TODO_', label: 'Accuracy on Celeb-DF' },
    ],
    techStack: ['Python', 'TensorFlow', 'Keras', 'OpenCV', 'Flask', 'NumPy', 'dlib', 'MTCNN'],
  },

  {
    id: 'airdraw',
    tier: 'small',
    kind: 'Hand tracking',
    title: 'AirDraw: Gesture Drawing',
    short:
      'Draw, erase and zoom in the air with one hand, tracked by MediaPipe in real time and rendered to a browser canvas.',
    blurb: 'Draw in the air with one hand, tracked by webcam.',
    tags: ['MediaPipe', 'C++', 'Flask-SocketIO', 'Canvas'],
    detail: {
      problem: 'Hand tracking jitters, and keeping Python in the loop adds latency you feel.',
      built: '21 MediaPipe landmarks, smoothed gestures, and a C++ GPU bridge over TCP.',
      result: 'Draw, erase and pinch-zoom working end to end. Still in progress.',
    },
    year: '2026',
    role: 'Solo project',
    status: 'In progress',
    private: true,
    piece: { id: 'airdraw' },
    metrics: [
      { value: '21', label: 'hand landmarks tracked every frame' },
      { value: '3', label: 'gestures: draw, erase and pinch to zoom' },
      { value: '30 FPS', label: 'target camera feed' },
    ],
    techStack: ['Python', 'MediaPipe', 'OpenCV', 'C++', 'Bazel', 'ONNX', 'Flask-SocketIO', 'JavaScript', 'Canvas API'],
  },
];

export const projects = allProjects.filter((p) => !p.hidden);

projects.forEach((p, i) => {
  p.num = String(i + 1).padStart(2, '0');
});

/** Old ids that still arrive through shared links. */
const ALIASES = { ppe: 'constructsafe' };

export const getProject = (id) => projects.find((p) => p.id === (ALIASES[id] ?? id));

/** Metrics that have a real value, in display order. */
export const liveMetrics = (p) => (p.metrics ?? []).filter((m) => m.value !== 'TODO_');
