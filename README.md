# Incident Response Simulator

A desktop-based cybersecurity training application built with Python and
Tkinter. It presents simulated security incidents and lets users
practice choosing appropriate incident-response actions.

## Features

-   **Three incident categories:** Phishing, Ransomware, and Cloud
    Misconfiguration.
-   **Randomized scenarios:** Scenario descriptions, difficulty,
    severity, and business impact are selected for each session.
-   **Two analyst phases:** Analyst A and Analyst B each work through a
    six-incident phase.
-   **Interactive response choices:** Select an action for each incident
    and receive points for correct responses.
-   **Scoring and progression:** Easy, Medium, and Hard responses award
    5, 10, and 15 base points. A correct-answer streak can earn a
    5-point bonus, and score thresholds unlock higher levels and badges.
-   **Response guidance:** Includes a simple rule-based chatbot and
    action hints for traffic analysis and system isolation.
-   **Performance dashboard:** Displays response totals, analyst scores
    and accuracy, plus the scenario-based Mean Time to Detect (MTTD) and
    Mean Time to Respond (MTTR) metrics.
-   **Text report generation:** Exports session response details to
    `incident_report.txt`.

## Technology

-   Python 3
-   Tkinter and `ttk` for the desktop interface
-   Python standard-library modules: `random`, `datetime`, `os`, and
    `sys`

## Run from source

1.  Install Python 3 on Windows, macOS, or Linux.

2.  Make sure your Python installation includes Tkinter.

3.  Clone this repository:

    ``` bash
    git clone https://github.com/sunny06540/Incident-Response-Simulator.git
    cd Incident-Response-Simulator
    ```

4.  Run the application:

    ``` bash
    python per15.py
    ```

## Run on Windows

Windows users can launch the included `per15.exe` file. If Windows
displays a security warning, verify the file's source before choosing
whether to run it.

## Repository files

  File          Description
  ------------- --------------------------------------
  `per15.py`    Python source code for the simulator
  `per15.exe`   Windows executable build
  `logo .png`   Project logo

## Important notes

-   This is an educational simulator. Its scenarios and response choices
    are simplified for learning and do not connect to live security
    systems or perform real incident containment.
-   MTTD and MTTR values are generated as part of the simulated
    scenarios; they are not measured from real incident-response
    activity.
-   The chatbot provides predefined, rule-based guidance; it is not a
    live AI assistant.
-   The executable is intended for Windows. Running from source requires
    Python with Tkinter.

## Project

**Category:** Cybersecurity · Incident Response · Python Desktop
Application
