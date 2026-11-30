Hybrid Cipher Selector – SIMON-32/64 

<p align="center">
<b>An Adaptive Hardware-Based Ciphergraphic Selection System Using Verilog</b>
</p>

<p align="center">
<img src="https://img.shields.io/badge/HDL-Verilog-blue" />
<img src="https://img.shields.io/badge/Platform-Tiny%20Tapeout-purple" />
<img src="https://img.shields.io/badge/Architecture-Hybrid%20Cipher-green" />
<img src="https://img.shields.io/badge/License-Apache%202.0-orange" />
</p>

Overview

The Hybrid Cipher Selector is a hardware-based Ciphergraphic architecture that dynamically selects between AES and SIMON-32/64 based on application requirements and operating conditions.

The system uses a rule-based selection mechanism that considers parameters such as:

Communication protocol (TCP/UDP)
Destination port information
Packet length
Packet arrival rate
Source trust level
Anomaly score
Power constraints
Latency requirements
Hardware acceleration availability

Based on these parameters, the selection logic determines whether AES or SIMON is more suitable.

The SIMON-32/64 lightweight block Cipher is implemented directly in hardware using Verilog. AES execution is delegated to the host system when AES is selected, with an AES_REQ signal indicating the requirement.

The design is developed as a Tiny Tapeout 1×1 digital ASIC project.

Objectives
Develop an adaptive Ciphergraphic algorithm selection mechanism.
Integrate a lightweight SIMON-32/64 Cipher core in hardware.
Implement rule-based decision-making for AES and SIMON selection.
Consider security, latency, power, packet characteristics, and hardware support.
Provide a hardware interface for communicating with a host processor.
Explore efficient hardware implementation of lightweight Ciphergraphic systems.

System Architecture

The design consists of three primary components:

1. Ciphergraphic Selection Logic

The selection module evaluates incoming configuration parameters and calculates separate suitability scores for AES and SIMON.

The algorithm with the higher score is selected.

The selection logic considers:

Security requirements
Packet size
Hardware support
Power mode
Latency requirements

If both algorithms receive equal scores, the selector reports an error/tie condition.

2. SIMON-32/64 Encryption Core

SIMON-32/64 is a lightweight block Cipher designed for resource-constrained hardware environments.

The SIMON implementation consists of:

Key Schedule: Generates round keys from the supplied 64-bit key.
Round Logic: Performs the iterative encryption operations.
F Function: Implements the nonlinear transformation used in the Cipher.
Datapath: Processes the 32-bit plaintext through the encryption rounds.
Top Module: Coordinates the encryption operation and completion signal.

The hardware accepts:

32-bit plaintext
64-bit encryption key

It produces a 32-bit Ciphertext.

3. AES Request Interface

AES is not implemented as an on-chip encryption core in this design.

When the selection logic chooses AES, the hardware asserts the AES_REQ status flag. The host processor can then perform AES encryption externally.

This approach allows the system to support both lightweight on-chip encryption and host-assisted AES processing.

Working Principle

The overall operation follows these steps:

The host writes plaintext, encryption key, and configuration parameters into the hardware registers.
The selection logic evaluates the communication and operating parameters.
AES and SIMON suitability scores are calculated.
The appropriate Ciphergraphic algorithm is selected.
If SIMON is selected, the on-chip SIMON-32/64 encryption core starts processing.
If AES is selected, the hardware asserts AES_REQ for host-side AES execution.
The DONE signal indicates completion of the hardware request.
The host reads the resulting Ciphertext or status information.

The system also supports a FORCE_SIMON input, which bypasses the automatic selection decision and directly selects the SIMON encryption core.

Selection Algorithm

The selection mechanism uses a weighted scoring approach.

The AES score is calculated as:

text
AES_SCORE =
    3 × (High Security)
  + 2 × (High Packet Length)
  + 2 × (Hardware Support)
  - 2 × (Low Power Mode)
  - 1 × (Latency Requirement)


The SIMON score is calculated as:

text
SIMON_SCORE =
    3 × (Low Power Mode)
  + 2 × (Hardware Not Supported)
  + 2 × (Latency Requirement)
  + 1 × (Low Packet Length)
  + 1 × (Medium Packet Length)
  - 2 × (High Security)
  - 1 × (High Packet Length)


The selection decision is:

Condition	Selection
AES score > SIMON score	AES
SIMON score > AES score	SIMON
AES score = SIMON score	Error / Tie

The security classification is derived from packet type, packet length, packet rate, source trust, and anomaly score.

Hardware Interface

The design uses the standard Tiny Tapeout interface.

Signal	Width	Description
ui_in	8 bits	Data input bus
uo_out	8 bits	Data output bus
uio_in	8 bits	Address and control inputs
uio_out	8 bits	Status output
uio_oe	8 bits	Output enable
clk	1 bit	Clock
rst_n	1 bit	Active-low reset
ena	1 bit	Enable input
Control Signals
Signal	Description
WE	Enables register write operations
START	Starts a Ciphergraphic request
FORCE_SIMON	Forces SIMON selection
DONE	Indicates request completion
AES_REQ	Requests host-side AES execution
BUSY	Indicates an ongoing SIMON operation
ERR	Indicates a selection tie or invalid selection
Register Map

The hardware uses a memory-mapped register interface.

Address	Write Operation	Read Operation
0–3	Plaintext (32 bits)	Ciphertext (32 bits)
4–11	Encryption key (64 bits)	Returns 0x00
12	Configuration register CFG0	Status register
13	Configuration register CFG1	CFG1 readback

CFG0 format:

text
CFG0 = {
    latency_req,
    src_trust,
    pac_rate[1:0],
    length[1:0],
    dst_port_502,
    protocol
}


CFG1 format:

text
CFG1 = {
    3'b000,
    power_mode[1:0],
    anomaly_score[1:0],
    hw_sup
}


Status register (address 12):

text
STATUS = {
    2'b00,
    ERR,
    AES_REQ,
    DONE,
    BUSY,
    crypt_sel[1:0]
}

Repository Structure
text
simon_Cipher/
│
├── src/
│   ├── project.v
│   ├── selection_logic.v
│   ├── simon_top_clean.v
│   ├── simon_key_schedule.v
│   ├── simon_datapath.v
│   ├── simon_round.v
│   └── simon_f_function.v
│
├── test/
│   ├── Makefile
│   ├── tb.v
│   └── README.md
│
├── docs/
│
├── .github/
│   └── workflows/
│
├── info.yaml
├── LICENSE
└── README.md

File Descriptions
File	Function
project.v	Top-level Tiny Tapeout module and register interface
selection_logic.v	Security evaluation and AES/SIMON selection
simon_top_clean.v	SIMON encryption top module
simon_key_schedule.v	SIMON key generation
simon_datapath.v	Encryption datapath
simon_round.v	SIMON round operations
simon_f_function.v	Nonlinear F-function
info.yaml	Tiny Tapeout project configuration
🛠️ Technologies Used
Verilog HDL – Hardware description and RTL implementation.
SIMON-32/64 – Lightweight block Cipher.
AES – Host-assisted Ciphergraphic algorithm.
Tiny Tapeout – Small-scale ASIC design and fabrication platform.
LibreLane – ASIC implementation flow.
Icarus Verilog – RTL simulation.
Cocotb – Python-based hardware verification.
GTKWave – Waveform visualization.

Getting Started
1. Clone the Repository
bash
git clone https://github.com/RVCE-ECE/simon_Cipher.git
cd simon_Cipher

2. Install Prerequisites

Install the required simulation tools:

Icarus Verilog
Python 3
Cocotb
GNU Make

Install Cocotb using:

bash
pip install cocotb

3. Run RTL Simulation

Navigate to the test directory:

bash
cd test


Run the testbench:

bash
make -B


This executes the RTL simulation and checks the hardware outputs using the configured testbench.

4. View Simulation Waveforms

If waveform generation is enabled, view the resulting waveform using GTKWave:

bash
gtkwave tb.fst


Alternatively, use Surfer:

bash
surfer tb.fst

5. ASIC Implementation

The project follows the Tiny Tapeout design flow.

The GitHub Actions workflow can be used to build the ASIC implementation using LibreLane.

For more information:

https://tinytapeout.com/
https://tinytapeout.com/hdl/testing/
Testing and Verification

The project includes a Cocotb-based testbench environment for RTL verification.

The design can be evaluated for:

SIMON encryption functionality.
AES/SIMON selection decisions.
Register read and write operations.
START and DONE control behavior.
FORCE_SIMON functionality.
Status register updates.
Reset behavior.
Hardware interface operation.

Simulation waveforms can be used to inspect internal signals and verify the operation of the design.

Applications

Potential applications of the hybrid Ciphergraphic architecture include:

Internet of Things (IoT) devices.
Resource-constrained embedded systems.
Low-power communication systems.
Hardware-assisted network security.
Adaptive Ciphergraphic processing.
Security-aware hardware architectures.
Future Enhancements
Integrate a dedicated AES hardware encryption core.
Extend the architecture to support additional lightweight Ciphergraphic algorithms.
Improve the algorithm selection mechanism using adaptive or machine-learning-based decision systems.
Optimize hardware area, power consumption, and operating frequency.
Add comprehensive Ciphergraphic test vectors and formal verification.
Explore FPGA and ASIC implementations.
Project Contributors

Developed by students of the Department of Electronics and Communication Engineering, R.V. College of Engineering (RVCE).

Vaibhavi D
Suhani Tandle
Sri Charan S
Srinidhi H
Shylashree N
Acknowledgements

We sincerely acknowledge the Centre of Excellence in Information and Communication and Advanced Systems (CoE-ICAS) and the Department of Electronics and Communication Engineering, RVCE, for providing the necessary resources and support.

We express our special gratitude to:

Dr. H. V. Ravish Aradhya – HoD, ECE
Dr. K. R. Usha Rani – Associate Dean-PG
Dr. K. S. Geetha – Vice Principal
Dr. K. N. Subramanya – Principal

Their guidance, encouragement, and support contributed significantly to this project.
DISCLAIMER :  This is an educational/research implementation only . 
License

This project is licensed under the Apache License 2.0.

See the LICENSE file for details.

<p align="center">
<b>Hybrid Cipher Selector – Adaptive Security Through Hardware Intelligence</b>
<br>
Developed at RV College of Engineering
</p>

Disclaimer and Research Scope

This project is an academic hardware-design and research implementation developed at R.V. College of Engineering (RVCE).

The project demonstrates RTL design concepts, hardware architecture, and algorithm-selection logic using publicly documented cryptographic algorithms.

The SIMON-32/64 implementation is intended for educational and hardware-design research.
AES processing is delegated to an external host processor; no AES encryption core is implemented on-chip.
This project is not a certified cryptographic product or a production-ready security solution.
No claim of export-control classification or regulatory exemption is made.

The project is intended for academic study, experimentation, and research purposes.
