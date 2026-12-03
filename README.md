# Personal Budget Tracker 

A Python-based Personal Budget Tracker that helps users manage their personal finances by recording income and expenses, organising transactions into categories, searching financial records and generating spending summaries.

The project provides two interfaces:

* **Command Line Interface (CLI):** A text-based interface for users who prefer working in the terminal.
* **Graphical User Interface (GUI):** A user-friendly desktop application built with Python Tkinter.

Both interfaces share a common core logic module, ensuring consistent functionality, code reusability and reduced duplication.

## Features

* **Income & Expense Tracking:** Record and manage financial transactions.
* **Transaction Categorisation:** Organise transactions into different categories.
* **Search & Filter:** Find transactions based on relevant criteria.
* **Financial Summaries:** Generate summaries of income, expenses and balances.
* **Sorting:** Organise transaction records for easier analysis.
* **Data Persistence:** Store transaction records locally using JSON.
* **Dual Interfaces:** Choose between a command-line or graphical experience.
* **Shared Core Logic:** Both interfaces use the same underlying business logic.

## Technologies Used

* **Language:** Python
* **GUI Framework:** Tkinter
* **Data Storage:** JSON
* **Data Structures:** Lists and Dictionaries
* **Core Concepts:** Searching, Sorting, Financial Calculations and Modular Programming

## Project Structure

```text
budget_tracker/
│
├── budget_cli.py        # Command Line Interface
├── budget_gui.py        # Graphical User Interface (Tkinter)
├── budget_logic.py      # Shared application logic
├── transactions.json    # Transaction data storage
└── README.md            # Project documentation
```

## Getting Started

### Prerequisites

* Python 3.x installed on your system.
* Tkinter (usually included with standard Python installations).

### Installation

1. Clone the repository:

```bash
git clone <YOUR_REPOSITORY_URL>
```

2. Navigate to the project directory:

```bash
cd budget_tracker
```

### Running the Application

**1. Command Line Version**

```bash
python3 budget_cli.py
```

**2. Graphical User Interface**

```bash
python3 budget_gui.py
```

## Data Storage

The application uses a local JSON file (`transactions.json`) to store transaction records. This allows financial data to persist between application sessions without requiring an external database.

## Software Design

The application follows a modular programming approach:

* `budget_logic.py` contains the shared functionality, including transaction management and financial calculations.
* `budget_cli.py` provides the terminal-based interface.
* `budget_gui.py` provides the graphical interface using Tkinter.
* `transactions.json` stores the application's transaction data.

This separation makes the application easier to maintain, test and extend.

## Testing

Both application versions were tested using a structured test plan covering:

* Normal input scenarios.
* Boundary conditions.
* Invalid input handling.
* Transaction management.
* Searching and sorting.
* Financial calculations.

## Future Improvements

Potential enhancements include:

* Monthly and yearly financial reports.
* Interactive charts and spending visualisations.
* Exporting reports to CSV or PDF.
* Budget limits and spending alerts.
* Database integration.
* Improved user authentication and data security.

## Author

**Abdur Raffay**

Developed as a Python programming project demonstrating data structures, algorithms, modular software design and GUI development.

---

*If you find this project useful, feel free to explore the code and contribute.*
