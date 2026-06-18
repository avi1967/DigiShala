CREATE DATABASE IF NOT EXISTS `digishala`;
USE `digishala`;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `students`;
DROP TABLE IF EXISTS `marks`;
DROP TABLE IF EXISTS `certificates`;
DROP TABLE IF EXISTS `bulletin`;
DROP TABLE IF EXISTS `attendance`;
DROP TABLE IF EXISTS `appointments`;
DROP TABLE IF EXISTS `alerts`;

CREATE TABLE `alerts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int DEFAULT NULL,
  `message` text COLLATE utf8mb4_unicode_ci,
  `date` date DEFAULT NULL,
  `parent_response` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `alerts` (`id`, `student_id`, `message`, `date`, `parent_response`) VALUES (1, 2, 'Student marked absent on 2025-11-02. Reason: sickness', '2025-12-21', NULL);
INSERT INTO `alerts` (`id`, `student_id`, `message`, `date`, `parent_response`) VALUES (2, 2, 'Student marked absent on 2025-11-03. Please provide a reason.', '2025-12-21', NULL);
INSERT INTO `alerts` (`id`, `student_id`, `message`, `date`, `parent_response`) VALUES (3, 2, 'Student marked absent on 2025-11-02. Please provide a reason.', '2025-12-21', NULL);

CREATE TABLE `appointments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int DEFAULT NULL,
  `teacher` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `datetime` datetime DEFAULT NULL,
  `purpose` text COLLATE utf8mb4_unicode_ci,
  `status` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `appointments` (`id`, `student_id`, `teacher`, `datetime`, `purpose`, `status`) VALUES (1, 1, 'Class Teacher', '2025-12-22 12:30:00', 'Discuss Marks', 'APPROVED');

CREATE TABLE `attendance` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `attendance_date` date NOT NULL,
  `status` enum('PRESENT','ABSENT') COLLATE utf8mb4_unicode_ci NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `reason` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_attendance` (`student_id`,`attendance_date`),
  CONSTRAINT `fk_attendance_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (1, 1, '2024-03-01', 'ABSENT', '2025-12-20 17:02:34', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (2, 1, '2024-03-02', 'ABSENT', '2025-12-20 17:02:34', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (3, 1, '2024-03-03', 'ABSENT', '2025-12-20 17:02:34', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (4, 1, '2024-03-04', 'ABSENT', '2025-12-20 17:02:34', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (5, 2, '2024-03-01', 'PRESENT', '2025-12-20 17:02:34', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (6, 2, '2025-11-01', 'PRESENT', '2025-12-21 22:37:15', NULL);
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (7, 2, '2025-11-02', 'ABSENT', '2025-12-21 22:37:23', 'sickness');
INSERT INTO `attendance` (`id`, `student_id`, `attendance_date`, `status`, `created_at`, `reason`) VALUES (8, 2, '2025-11-03', 'ABSENT', '2025-12-21 22:43:02', NULL);

CREATE TABLE `bulletin` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `content` text COLLATE utf8mb4_unicode_ci,
  `file` varchar(200) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_by` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `created_at` date DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `bulletin` (`id`, `title`, `content`, `file`, `created_by`, `created_at`) VALUES (1, 'assignments', 'assignment given', NULL, 'teacher1', '2025-12-21');

CREATE TABLE `certificates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `title` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `description` text COLLATE utf8mb4_unicode_ci,
  `file_name` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `issued_date` date DEFAULT NULL,
  `uploaded_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `student_id` (`student_id`),
  CONSTRAINT `certificates_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE `marks` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `subject` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `marks_obtained` decimal(5,2) NOT NULL,
  `max_marks` decimal(5,2) NOT NULL,
  `assessment_name` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `assessment_date` date NOT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `exam_name` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `fk_marks_student` (`student_id`),
  CONSTRAINT `fk_marks_student` FOREIGN KEY (`student_id`) REFERENCES `students` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (1, 1, 'Mathematics', '18.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (2, 1, 'Mathematics', '20.00', '50.00', 'Unit Test 2', '2024-02-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (3, 1, 'Science', '42.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (4, 1, 'English', '45.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (5, 2, 'Mathematics', '45.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (6, 2, 'Science', '48.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);
INSERT INTO `marks` (`id`, `student_id`, `subject`, `marks_obtained`, `max_marks`, `assessment_name`, `assessment_date`, `created_at`, `exam_name`) VALUES (7, 2, 'English', '46.00', '50.00', 'Unit Test 1', '2024-01-10', '2025-12-20 17:02:24', NULL);

CREATE TABLE `students` (
  `id` int NOT NULL AUTO_INCREMENT,
  `admission_number` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `full_name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL,
  `class_name` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `section` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `roll_number` int DEFAULT NULL,
  `parent_name` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `parent_phone` varchar(15) COLLATE utf8mb4_unicode_ci NOT NULL,
  `status` enum('ACTIVE','TRANSFERRED','DROPOUT') COLLATE utf8mb4_unicode_ci DEFAULT 'ACTIVE',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `admission_number` (`admission_number`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `students` (`id`, `admission_number`, `full_name`, `class_name`, `section`, `roll_number`, `parent_name`, `parent_phone`, `status`, `created_at`) VALUES (1, 'ADM001', 'Rahul Sharma', '8', 'A', 12, 'Anita Sharma', '9876543210', 'ACTIVE', '2025-12-20 17:02:12');
INSERT INTO `students` (`id`, `admission_number`, `full_name`, `class_name`, `section`, `roll_number`, `parent_name`, `parent_phone`, `status`, `created_at`) VALUES (2, 'ADM002', 'Priya Verma', '8', 'A', 15, 'Sunita Verma', '9123456789', 'ACTIVE', '2025-12-20 17:02:12');

CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `password` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `role` enum('TEACHER','PARENT') COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `student_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO `users` (`id`, `username`, `password`, `role`, `student_id`) VALUES (1, 'teacher1', 'pass123', 'TEACHER', NULL);
INSERT INTO `users` (`id`, `username`, `password`, `role`, `student_id`) VALUES (2, 'parent1', 'pass123', 'PARENT', 1);

SET FOREIGN_KEY_CHECKS = 1;