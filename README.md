# 🔐 HealthCrypt — AES-256 Secure File Encryption

**A Python-based file encryption application designed to demonstrate secure storage and integrity verification of sensitive healthcare documents using AES-256 cryptography.**

HealthCrypt provides a desktop interface for encrypting and decrypting files, protecting their contents through password-derived cryptographic keys, and demonstrating the security differences between AES encryption modes.

## 📌 Overview

Healthcare documents such as patient reports, medical images, laboratory results, and other sensitive files require protection against unauthorized access and modification.

**HealthCrypt** addresses this problem through a file encryption and decryption system built using Python and PyCryptodome.

The application combines AES-256-CBC encryption, PBKDF2-based key derivation, and HMAC-SHA256 authentication to protect files and verify their integrity before decryption.

It also includes an interactive ECB vs CBC visualization to demonstrate how different encryption modes affect information leakage.

## ✨ Key Features

- **AES-256 Encryption:** Encrypts files using AES-256 in CBC mode.
- **Secure Key Derivation:** Uses PBKDF2-HMAC-SHA256 with 200,000 iterations.
- **File Integrity Verification:** Uses HMAC-SHA256 to detect unauthorized modifications.
- **Password Strength Indicator:** Provides real-time password strength feedback.
- **Secure File Decryption:** Verifies file integrity before decrypting its contents.
- **File Format Support:** Handles different file types, including PDF, PNG, TXT, and DOCX.
- **ECB vs CBC Visualization:** Demonstrates how encryption modes affect visible image patterns.
- **Desktop Interface:** Provides an interactive dark-themed GUI built using Tkinter.

## 🧠 Cryptographic Architecture

HealthCrypt combines encryption and authentication to protect stored files.

### 1. AES-256-CBC Encryption

The application uses Advanced Encryption Standard (AES) with a 256-bit encryption key and Cipher Block Chaining (CBC) mode.

- Encryption key size: 256 bits
- Block size: 128 bits
- Encryption mode: CBC
- Padding: PKCS#7

### 2. Password-Based Key Derivation

The application uses PBKDF2 with HMAC-SHA256 to derive cryptographic keys from the user's password.

| Parameter | Value |
|---|---|
| Key derivation | PBKDF2 |
| Hash function | SHA-256 |
| Iterations | 200,000 |
| Derived key material | 64 bytes |
| Encryption key | 32 bytes |
| Authentication key | 32 bytes |

The derived material is separated into two independent keys: one for encryption and another for message authentication.

### 3. HMAC-SHA256 Authentication

HMAC-SHA256 provides file integrity verification.

Before decryption, the application verifies the authentication tag. If the password is incorrect or the encrypted file has been modified, the verification fails and decryption is rejected.

### 4. Random Salt and Initialization Vector

Each encryption operation generates:
- A random 16-byte salt.
- A random 16-byte initialization vector (IV).

This ensures that encrypting identical file contents with the same password produces different encrypted outputs.

### 🔒 Encrypted File Structure

The application uses the following custom file format:

```text
+-------------------------------+
| MAGIC IDENTIFIER (8 bytes)    |
+-------------------------------+
| RANDOM SALT (16 bytes)        |
+-------------------------------+
| INITIALIZATION VECTOR (16 B)  |
+-------------------------------+
| ENCRYPTED CIPHERTEXT          |
+-------------------------------+
| HMAC-SHA256 TAG (32 bytes)    |
+-------------------------------+
```

The original filename is stored inside the encrypted plaintext, allowing it to be recovered during decryption.

## ⚙️ Application Workflow

### File Encryption

1. Select a file using the file browser.
2. Enter a password and confirm it.
3. The application generates a random salt and IV.
4. PBKDF2 derives the encryption and authentication keys.
5. The file is encrypted using AES-256-CBC.
6. HMAC-SHA256 generates an authentication tag.
7. The encrypted file is saved with the `.locked` extension.

### File Decryption

1. Select the encrypted `.locked` file.
2. Enter the original password.
3. Derive the cryptographic keys using PBKDF2.
4. Verify the HMAC authentication tag.
5. Decrypt the file only after successful authentication.
6. Restore the original file contents and filename.

**Important:** An incorrect password or modified encrypted file causes authentication to fail before plaintext is written.

## 🖥️ Application Modules

| Module | Functionality |
|---|---|
| Lock File | Encrypts selected files |
| Unlock File | Authenticates and decrypts encrypted files |
| Password Strength | Evaluates password complexity |
| ECB vs CBC | Visualizes encryption-mode differences |

## 🔬 AES-256 ECB vs CBC Demonstration

HealthCrypt includes a practical demonstration comparing Electronic Codebook (ECB) and Cipher Block Chaining (CBC).

The same image is encrypted using both modes to illustrate how ECB can preserve visible patterns when identical plaintext blocks occur.

CBC uses an initialization vector and chains blocks to avoid this pattern leakage.

The application displays:
- Original image
- AES-256-ECB encrypted visualization
- AES-256-CBC encrypted visualization
- Repeated-block statistics

This module demonstrates why ECB is unsuitable for protecting structured image data and why the application uses CBC for its file encryption workflow.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Tkinter | Desktop GUI |
| PyCryptodome | AES encryption and cryptographic operations |
| Pillow (PIL) | Image processing and visualization |
| PBKDF2 | Password-based key derivation |
| HMAC-SHA256 | File integrity and authentication |
| unittest | Automated testing |

## 📂 Project Structure

```text
HealthCrypt/
│
├── app.py
│   └── Desktop application and GUI
│
├── locker_core.py
│   └── Cryptographic implementation
│
├── requirements.txt
│   └── Project dependencies
│
├── test_locker.py
│   └── Automated test cases
│
├── medicine.png
├── medicine.png.locked
├── medicine_unlocked.png
├── medicine_unlocked.png.locked
│   └── Sample demonstration files
│
├── patient_report.pdf
│   └── Sample report
│
├── 590013615_Hari_Om_Gupta_PBA2_HealthCrypt.pptx
│   └── Project presentation
│
└── README.md
```

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Hariom2918/HealthCrypt.git
```

### 2. Navigate to the Project Directory

```bash
cd HealthCrypt
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows**
```bash
venv\Scripts\activate
```

**Linux / macOS**
```bash
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

The project requires:

```text
pycryptodome>=3.20
pillow>=10.0
```

Make sure Tkinter is available in your Python installation.

### 5. Run the Application

```bash
python app.py
```

The HealthCrypt desktop application will launch.

## 🧪 Testing

HealthCrypt includes automated test cases to validate its encryption and decryption functionality.

Run the test suite:

```bash
python test_locker.py
```

The tests cover:

- Encryption and decryption of different file types.
- Verification that repeated encryption produces different ciphertext.
- Rejection of incorrect passwords.
- Detection of file tampering.
- Rejection of invalid encrypted-file formats.
- Verification of independent 256-bit encryption and authentication keys.
- ECB vs CBC image-pattern demonstration.

## 🔮 Future Improvements

- Integration of authenticated encryption modes such as AES-GCM.
- Secure key-management integration.
- User authentication and access-control mechanisms.
- Audit logging for file access and encryption operations.
- Secure cloud-based document storage.
- Multi-user support and role-based permissions.
- Improved key backup and recovery mechanisms.

## ⚠️ Security Disclaimer

HealthCrypt is an educational cryptography project demonstrating secure file encryption concepts.

It is not a certified healthcare information system and has not been established as compliant with HIPAA or other healthcare data-protection regulations.

Do not use this prototype to store or process real patient records. Use synthetic or sample files for testing and demonstrations.

## 👨‍💻 Author

**Hari Om Gupta**

B.Tech — Computer Science and Engineering

GitHub: [@Hariom2918](https://github.com/Hariom2918)

## 📄 Project Presentation

[View HealthCrypt Project Presentation](590013615_Hari_Om_Gupta_PBA2_HealthCrypt.pptx)

---

⭐ If you find this project interesting, consider giving the repository a star!

*Securing sensitive information through practical cryptographic engineering.*
