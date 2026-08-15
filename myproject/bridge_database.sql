-- ==============================================================================
-- BRIDGE - Smart Internship Portal Complete SQL Database Schema
-- Compatible with MySQL 5.7+, MySQL 8.0+, MariaDB, and PostgreSQL
-- ==============================================================================

-- Create Database
CREATE DATABASE IF NOT EXISTS bridge_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bridge_db;

-- ------------------------------------------------------------------------------
-- 1. Table: myapp_student (Student Profile & Verification Data)
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS myapp_application;
DROP TABLE IF EXISTS myapp_internship;
DROP TABLE IF EXISTS myapp_company;
DROP TABLE IF EXISTS myapp_student;

CREATE TABLE myapp_student (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    dob DATE NULL,
    college VARCHAR(200) NOT NULL,
    branch VARCHAR(100) NOT NULL,
    year VARCHAR(20) NOT NULL,
    field VARCHAR(50) NOT NULL,
    skills LONGTEXT NOT NULL,
    photo VARCHAR(100) NULL,
    resume VARCHAR(100) NULL,
    id_proof VARCHAR(100) NULL,
    portfolio VARCHAR(100) NULL,
    password VARCHAR(128) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 2. Table: myapp_company (Company & Employer Details)
-- ------------------------------------------------------------------------------
CREATE TABLE myapp_company (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(254) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    website VARCHAR(200) NULL,
    industry VARCHAR(100) NOT NULL,
    logo VARCHAR(100) NULL,
    registration_doc VARCHAR(100) NULL,
    password VARCHAR(128) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 3. Table: myapp_internship (Internship Listings & Openings)
-- ------------------------------------------------------------------------------
CREATE TABLE myapp_internship (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NULL,
    company_name_override VARCHAR(150) NULL,
    title VARCHAR(200) NOT NULL,
    domain VARCHAR(50) NOT NULL,
    skills LONGTEXT NOT NULL,
    courses LONGTEXT NULL,
    duration VARCHAR(50) NOT NULL,
    stipend VARCHAR(50) NOT NULL,
    location VARCHAR(100) NOT NULL DEFAULT 'Remote',
    seats INT NOT NULL DEFAULT 10,
    apply_link VARCHAR(200) NULL,
    start_date DATE NULL,
    end_date DATE NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'Open',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_internship_company FOREIGN KEY (company_id) 
        REFERENCES myapp_company(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- 4. Table: myapp_application (Student Internship Applications)
-- ------------------------------------------------------------------------------
CREATE TABLE myapp_application (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    student_id BIGINT NOT NULL,
    internship_id BIGINT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'Applied',
    applied_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT uk_student_internship UNIQUE (student_id, internship_id),
    CONSTRAINT fk_application_student FOREIGN KEY (student_id) 
        REFERENCES myapp_student(id) ON DELETE CASCADE,
    CONSTRAINT fk_application_internship FOREIGN KEY (internship_id) 
        REFERENCES myapp_internship(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------------
-- Performance Indexes
-- ------------------------------------------------------------------------------
CREATE INDEX idx_student_email ON myapp_student(email);
CREATE INDEX idx_student_branch ON myapp_student(branch);
CREATE INDEX idx_company_email ON myapp_company(email);
CREATE INDEX idx_internship_domain ON myapp_internship(domain);
CREATE INDEX idx_internship_status ON myapp_internship(status);
CREATE INDEX idx_application_status ON myapp_application(status);
CREATE INDEX idx_application_student ON myapp_application(student_id);
CREATE INDEX idx_application_internship ON myapp_application(internship_id);

-- ------------------------------------------------------------------------------
-- Initial Seed Records (Sample Verified Openings)
-- ------------------------------------------------------------------------------
INSERT INTO myapp_internship (company_name_override, title, domain, skills, courses, duration, stipend, location, seats, status) VALUES
('TechNova Pvt. Ltd.', 'Web Development Intern', 'Tech', 'HTML5, CSS3, JavaScript, React basics', 'https://www.w3schools.com/html/', '2 Months', '8,000', 'Remote', 20, 'Open'),
('AlphaTech Labs', 'AI & Machine Learning Intern', 'Tech', 'Python, Pandas, Scikit-learn, ML Basics', 'https://www.coursera.org/', '3 Months', '10,000', 'Remote', 15, 'Open'),
('ByteSoft Innovations', 'Mobile App Developer Intern', 'Tech', 'Flutter, Dart, REST API Integration', 'https://flutter.dev/docs', '3 Months', '12,000', 'Hybrid', 10, 'Open'),
('CodeCrafters Studio', 'Backend Developer Intern', 'Tech', 'Node.js, Express, MongoDB, Postman', 'https://nodejs.org/en/docs/', '2 Months', '9,000', 'Remote', 12, 'Open'),
('DataMinds Analytics', 'Data Analyst Intern', 'Tech', 'SQL, Python, Excel PowerQuery, Tableau', 'https://www.kaggle.com/learn', '2 Months', '8,500', 'On-Site', 10, 'Open'),
('CyberShield Defense', 'Cybersecurity Intern', 'Tech', 'Networking, Linux, OWASP Top 10, Wireshark', 'https://www.cybrary.it/', '3 Months', '11,000', 'Remote', 8, 'Open'),
('GrowthPulse Media', 'Social Media Marketing Intern', 'Marketing', 'Canva, Content Planning, Analytics, Reels', 'https://hubspot.com/academy', '2 Months', '7,000', 'Remote', 12, 'Open'),
('RankBoost Digital', 'SEO & SEM Specialist Intern', 'Marketing', 'Google Analytics, Keyword Research, Ahrefs', 'https://moz.com/beginners-guide-to-seo', '3 Months', '8,000', 'Hybrid', 8, 'Open'),
('PixelCraft Studio', 'UI/UX Design Intern', 'Design', 'Figma, Wireframing, User Journey, Prototyping', 'https://figma.com/resources', '3 Months', '10,000', 'Remote', 10, 'Open'),
('VectorArt Agency', 'Graphic Design & Brand Intern', 'Design', 'Adobe Illustrator, Photoshop, Typography', 'https://helpx.adobe.com/illustrator/tutorials.html', '2 Months', '8,000', 'Hybrid', 8, 'Open'),
('HRConnect Global', 'Human Resource & Talent Intern', 'Non-Tech', 'Communication, MS Excel, Candidate Screening', 'https://www.shrm.org/', '2 Months', '7,000', 'Remote', 8, 'Open'),
('EventMasters Live', 'Event Management Intern', 'Non-Tech', 'Operations Planning, Logistics, Vendor Relations', 'https://www.eventbrite.com/blog/', '3 Months', '8,000', 'On-Site', 12, 'Open');
