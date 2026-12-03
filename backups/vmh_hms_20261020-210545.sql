-- MariaDB dump 10.19  Distrib 10.4.32-MariaDB, for Win64 (AMD64)
--
-- Host: localhost    Database: vmh_hms
-- ------------------------------------------------------
-- Server version	10.4.32-MariaDB

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `admins`
--

DROP TABLE IF EXISTS `admins`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `admins` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `admin_id` varchar(16) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `ix_admins_admin_id` (`admin_id`),
  CONSTRAINT `admins_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `admins`
--

LOCK TABLES `admins` WRITE;
/*!40000 ALTER TABLE `admins` DISABLE KEYS */;
INSERT INTO `admins` VALUES (1,1,'VMH-A-000001','2026-10-05 23:55:40','2026-10-05 23:55:40');
/*!40000 ALTER TABLE `admins` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `alembic_version`
--

DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alembic_version`
--

LOCK TABLES `alembic_version` WRITE;
/*!40000 ALTER TABLE `alembic_version` DISABLE KEYS */;
/*!40000 ALTER TABLE `alembic_version` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `appointments`
--

DROP TABLE IF EXISTS `appointments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `appointments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `appointment_id` varchar(24) NOT NULL,
  `patient_id` int(11) NOT NULL,
  `doctor_id` int(11) NOT NULL,
  `department_id` int(11) DEFAULT NULL,
  `slot_start` datetime NOT NULL,
  `status` enum('PENDING','CONFIRMED','CHECKED_IN','IN_CONSULTATION','COMPLETED','CANCELLED','RESCHEDULED','NO_SHOW') NOT NULL,
  `reason` varchar(255) DEFAULT NULL,
  `is_follow_up` tinyint(1) NOT NULL,
  `checked_in_at` datetime DEFAULT NULL,
  `started_at` datetime DEFAULT NULL,
  `completed_at` datetime DEFAULT NULL,
  `cancelled_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_doctor_slot` (`doctor_id`,`slot_start`),
  UNIQUE KEY `ix_appointments_appointment_id` (`appointment_id`),
  KEY `ix_appointments_doctor_id` (`doctor_id`),
  KEY `ix_appointments_slot_start` (`slot_start`),
  KEY `ix_appointments_status` (`status`),
  KEY `ix_appointments_department_id` (`department_id`),
  KEY `ix_appointments_patient_id` (`patient_id`),
  CONSTRAINT `appointments_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `appointments_ibfk_2` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`),
  CONSTRAINT `appointments_ibfk_3` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=26 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `appointments`
--

LOCK TABLES `appointments` WRITE;
/*!40000 ALTER TABLE `appointments` DISABLE KEYS */;
INSERT INTO `appointments` VALUES (1,'APT-20261005-0001',1,1,1,'2026-09-21 09:00:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(2,'APT-20261005-0002',2,2,2,'2026-09-22 10:20:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(3,'APT-20261005-0003',3,3,3,'2026-09-23 11:40:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(4,'APT-20261005-0004',4,4,4,'2026-09-24 12:00:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(5,'APT-20261005-0005',5,5,5,'2026-09-25 09:20:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(6,'APT-20261005-0006',1,6,6,'2026-09-28 10:40:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(7,'APT-20261005-0007',2,1,1,'2026-09-28 11:00:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(8,'APT-20261005-0008',3,2,2,'2026-09-28 12:20:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(9,'APT-20261005-0009',4,3,3,'2026-09-29 09:40:00','NO_SHOW','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(10,'APT-20261005-0010',5,4,4,'2026-09-30 10:00:00','CANCELLED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(11,'APT-20261005-0011',1,5,5,'2026-10-01 11:20:00','CONFIRMED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(12,'APT-20261005-0012',2,6,6,'2026-10-02 12:40:00','PENDING','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(13,'APT-20261005-0013',3,1,1,'2026-10-05 09:00:00','PENDING','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(14,'APT-20261005-0014',4,2,2,'2026-10-05 10:20:00','CONFIRMED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(15,'APT-20261005-0015',5,3,3,'2026-09-21 11:40:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(16,'APT-20261005-0016',1,4,4,'2026-09-22 12:00:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(17,'APT-20261005-0017',2,5,5,'2026-09-23 09:20:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(18,'APT-20261005-0018',3,6,6,'2026-09-24 10:40:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(19,'APT-20261005-0019',4,1,1,'2026-09-25 11:00:00','COMPLETED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(20,'APT-20261005-0020',5,2,2,'2026-09-28 13:00:00','COMPLETED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(21,'APT-20261005-0021',1,3,3,'2026-09-28 09:40:00','NO_SHOW','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(22,'APT-20261005-0022',2,4,4,'2026-09-28 10:00:00','CANCELLED','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(23,'APT-20261005-0023',3,5,5,'2026-09-29 11:20:00','CONFIRMED','Follow-up visit',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(24,'APT-20261005-0024',4,6,6,'2026-09-30 12:40:00','PENDING','Regular check-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42'),(25,'APT-20261005-0025',1,1,1,'2026-10-06 10:00:00','CONFIRMED','Chest pain follow-up',0,NULL,NULL,NULL,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `appointments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `audit_logs`
--

DROP TABLE IF EXISTS `audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `audit_logs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) DEFAULT NULL,
  `user_role` varchar(16) DEFAULT NULL,
  `action` varchar(60) NOT NULL,
  `entity` varchar(60) DEFAULT NULL,
  `entity_id` varchar(64) DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `outcome` varchar(16) NOT NULL,
  `detail` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_audit_logs_user_id` (`user_id`),
  KEY `ix_audit_logs_entity` (`entity`),
  KEY `ix_audit_logs_created_at` (`created_at`),
  KEY `ix_audit_logs_action` (`action`),
  CONSTRAINT `audit_logs_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=197 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `audit_logs`
--

LOCK TABLES `audit_logs` WRITE;
/*!40000 ALTER TABLE `audit_logs` DISABLE KEYS */;
INSERT INTO `audit_logs` VALUES (1,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:13'),(2,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:13'),(3,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:13'),(4,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:29'),(5,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:30'),(6,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:46'),(7,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-05 23:56:46'),(8,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:47'),(9,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:48'),(10,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:48'),(11,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:48'),(12,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:56:48'),(13,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(14,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-05 23:59:09'),(15,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(16,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(17,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(18,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(19,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-05 23:59:09'),(20,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:21'),(21,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-06 00:17:21'),(22,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:22'),(23,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:22'),(24,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:22'),(25,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:22'),(26,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:22'),(27,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:58'),(28,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-06 00:17:58'),(29,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:59'),(30,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:59'),(31,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:59'),(32,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:59'),(33,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:17:59'),(34,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:06'),(35,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-06 00:20:06'),(36,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:06'),(37,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:06'),(38,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:06'),(39,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:07'),(40,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:07'),(41,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:20:42'),(42,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:21:10'),(43,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:23:17'),(44,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:24:55'),(45,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:26:11'),(46,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:27:05'),(47,1,'ADMIN','ML_TRAIN',NULL,NULL,NULL,'SUCCESS','noshow-20261005-185707','2026-10-06 00:27:07'),(48,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:27:37'),(49,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:27:46'),(50,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:17'),(51,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:21'),(52,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-06 00:28:21'),(53,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:22'),(54,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:22'),(55,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:22'),(56,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:22'),(57,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:22'),(58,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:53'),(59,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:54'),(60,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:54'),(61,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:28:54'),(62,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:29:02'),(63,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:17'),(64,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:31'),(65,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:45'),(66,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-06 00:30:45'),(67,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:45'),(68,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:46'),(69,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:46'),(70,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:46'),(71,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:30:46'),(72,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:31:49'),(73,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:32:31'),(74,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 00:33:17'),(75,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-06 21:06:07'),(76,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:07:06'),(77,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:08'),(78,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:47'),(79,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-07 00:59:47'),(80,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:49'),(81,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:49'),(82,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:49'),(83,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:49'),(84,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 00:59:49'),(85,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:58'),(86,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-07 01:02:59'),(87,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:59'),(88,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:59'),(89,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:59'),(90,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:59'),(91,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:02:59'),(92,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(93,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-07 01:09:20'),(94,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(95,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(96,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(97,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(98,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:09:20'),(99,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 01:10:03'),(100,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 09:27:29'),(101,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 09:27:48'),(102,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 09:29:07'),(103,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-07 09:29:39'),(104,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:46'),(105,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-09 18:47:46'),(106,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:47'),(107,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:47'),(108,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:47'),(109,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:47'),(110,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:48'),(111,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:58'),(112,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-09 18:47:58'),(113,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:58'),(114,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:58'),(115,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:58'),(116,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:58'),(117,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:47:59'),(118,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:48:54'),(119,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:48:54'),(120,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:49:06'),(121,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:49:06'),(122,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:49:06'),(123,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:57:29'),(124,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 18:58:00'),(125,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:47'),(126,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-09 22:42:48'),(127,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:48'),(128,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:48'),(129,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:48'),(130,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:48'),(131,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:42:48'),(132,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:48:45'),(133,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:48:57'),(134,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:49:13'),(135,1,'ADMIN','USER_CREATED','USER','VMH-D-000007','testclient','SUCCESS','DOCTOR:dr.livetest','2026-10-09 22:49:13'),(136,17,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:49:14'),(137,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:50:42'),(138,1,'ADMIN','USER_CREATED','USER','VMH-D-000009','testclient','SUCCESS','DOCTOR:dr.livetest2','2026-10-09 22:50:42'),(139,1,'ADMIN','USER_DELETED','USER','VMH-D-000009','testclient','SUCCESS','DOCTOR:dr.livetest2','2026-10-09 22:50:42'),(140,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:12'),(141,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-09 22:52:12'),(142,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:13'),(143,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:13'),(144,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:13'),(145,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:13'),(146,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:13'),(147,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:33'),(148,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-09 22:52:33'),(149,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:33'),(150,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:33'),(151,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:33'),(152,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:33'),(153,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:52:34'),(154,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 22:53:10'),(155,1,'ADMIN','USER_CREATED','USER','VMH-D-000011','testclient','SUCCESS','DOCTOR:dr.test.ff62d0','2026-10-09 22:53:10'),(156,1,'ADMIN','USER_DELETED','USER','VMH-D-000011','testclient','SUCCESS','DOCTOR:dr.test.ff62d0','2026-10-09 22:53:10'),(157,1,'ADMIN','USER_CREATED','USER','VMH-D-000013','testclient','SUCCESS','DOCTOR:dr.pw.ff62d0','2026-10-09 22:53:11'),(158,1,'ADMIN','ADMIN_PASSWORD_RESET','user','20','testclient','SUCCESS',NULL,'2026-10-09 22:53:11'),(159,1,'ADMIN','USER_DELETED','USER','VMH-D-000013','testclient','SUCCESS','DOCTOR:dr.pw.ff62d0','2026-10-09 22:53:11'),(160,1,'ADMIN','USER_CREATED','USER','VMH-N-000003','testclient','SUCCESS','NURSE:nr.ff62d0','2026-10-09 22:53:11'),(161,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 23:17:12'),(162,1,'ADMIN','USER_CREATED','USER','VMH-PH-000003','127.0.0.1','SUCCESS','PHARMACIST:e2e_1791587832','2026-10-09 23:17:13'),(163,1,'ADMIN','USER_DELETED','USER','VMH-PH-000003','127.0.0.1','SUCCESS','PHARMACIST:e2e_1791587832','2026-10-09 23:17:13'),(164,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 23:17:30'),(165,1,'ADMIN','USER_CREATED','USER','VMH-D-000015','127.0.0.1','SUCCESS','DOCTOR:dr.live.1791568050','2026-10-09 23:17:30'),(166,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-09 23:18:17'),(167,1,'ADMIN','USER_CREATED','USER','VMH-D-000017','127.0.0.1','SUCCESS','DOCTOR:dr.verify.18225','2026-10-09 23:18:18'),(168,1,'ADMIN','USER_DELETED','USER','VMH-D-000017','127.0.0.1','SUCCESS','DOCTOR:dr.verify.18225','2026-10-09 23:18:18'),(169,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:13'),(170,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-20 20:41:13'),(171,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:18'),(172,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:18'),(173,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:18'),(174,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:18'),(175,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:41:19'),(176,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:01'),(177,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-20 20:46:01'),(178,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:02'),(179,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:02'),(180,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:02'),(181,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:02'),(182,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:46:02'),(183,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:20'),(184,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-20 20:59:20'),(185,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:21'),(186,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:21'),(187,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:21'),(188,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:21'),(189,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 20:59:21'),(190,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:17'),(191,1,'ADMIN','LOGIN_FAILED',NULL,NULL,NULL,'FAILURE','failed attempt for admin1','2026-10-20 21:04:17'),(192,1,'ADMIN','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:18'),(193,12,'PATIENT','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:18'),(194,2,'DOCTOR','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:18'),(195,8,'NURSE','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:18'),(196,10,'PHARMACIST','LOGIN_SUCCESS',NULL,NULL,NULL,'SUCCESS',NULL,'2026-10-20 21:04:18');
/*!40000 ALTER TABLE `audit_logs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `care_instructions`
--

DROP TABLE IF EXISTS `care_instructions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `care_instructions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `doctor_id` int(11) NOT NULL,
  `instruction` text NOT NULL,
  `is_done` tinyint(1) NOT NULL,
  `done_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `doctor_id` (`doctor_id`),
  KEY `ix_care_instructions_patient_id` (`patient_id`),
  CONSTRAINT `care_instructions_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `care_instructions_ibfk_2` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `care_instructions`
--

LOCK TABLES `care_instructions` WRITE;
/*!40000 ALTER TABLE `care_instructions` DISABLE KEYS */;
INSERT INTO `care_instructions` VALUES (1,1,1,'Walk 20 minutes twice daily. Low-salt diet.',0,NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `care_instructions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `chat_messages`
--

DROP TABLE IF EXISTS `chat_messages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `chat_messages` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `session_id` int(11) NOT NULL,
  `role` varchar(16) NOT NULL,
  `content` text NOT NULL,
  `sources` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`sources`)),
  `feedback` varchar(8) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_chat_messages_session_id` (`session_id`),
  CONSTRAINT `chat_messages_ibfk_1` FOREIGN KEY (`session_id`) REFERENCES `chat_sessions` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `chat_messages`
--

LOCK TABLES `chat_messages` WRITE;
/*!40000 ALTER TABLE `chat_messages` DISABLE KEYS */;
INSERT INTO `chat_messages` VALUES (1,1,'user','What are visiting hours?',NULL,NULL,'2026-10-06 00:30:25'),(2,1,'assistant','I can\'t reach the local AI model right now, so I can only answer from my built-in knowledge base. Please try again later, or ask the front desk for help.','[{\"doc\": \"hospital_info.md\", \"heading\": \"Visiting Hours\", \"score\": 0.496}]',NULL,'2026-10-06 00:30:25'),(3,2,'user','What are visiting hours?',NULL,NULL,'2026-10-06 00:30:36'),(4,2,'assistant','I can\'t reach the local AI model right now, so I can only answer from my built-in knowledge base. Please try again later, or ask the front desk for help.','[{\"doc\": \"hospital_info.md\", \"heading\": \"Visiting Hours\", \"score\": 0.496}]',NULL,'2026-10-06 00:30:36'),(5,3,'user','hi',NULL,NULL,'2026-10-07 00:07:38'),(6,3,'assistant','I can\'t reach the local AI model right now, so I can only answer from my built-in knowledge base. Please try again later, or ask the front desk for help.','[]',NULL,'2026-10-07 00:07:38'),(7,4,'user','hi',NULL,NULL,'2026-10-07 09:30:03'),(8,4,'assistant','I can\'t reach the local AI model right now, so I can only answer from my built-in knowledge base. Please try again later, or ask the front desk for help.','[]',NULL,'2026-10-07 09:30:03');
/*!40000 ALTER TABLE `chat_messages` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `chat_sessions`
--

DROP TABLE IF EXISTS `chat_sessions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `chat_sessions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) DEFAULT NULL,
  `title` varchar(120) DEFAULT NULL,
  `flagged_safety` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_chat_sessions_user_id` (`user_id`),
  CONSTRAINT `chat_sessions_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `chat_sessions`
--

LOCK TABLES `chat_sessions` WRITE;
/*!40000 ALTER TABLE `chat_sessions` DISABLE KEYS */;
INSERT INTO `chat_sessions` VALUES (1,12,'What are visiting hours?',0,'2026-10-06 00:30:20'),(2,12,'What are visiting hours?',0,'2026-10-06 00:30:31'),(3,12,'hi',0,'2026-10-07 00:07:33'),(4,2,'hi',0,'2026-10-07 09:29:58');
/*!40000 ALTER TABLE `chat_sessions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dashboard_configs`
--

DROP TABLE IF EXISTS `dashboard_configs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `dashboard_configs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `widgets` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`widgets`)),
  PRIMARY KEY (`id`),
  KEY `ix_dashboard_configs_user_id` (`user_id`),
  CONSTRAINT `dashboard_configs_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dashboard_configs`
--

LOCK TABLES `dashboard_configs` WRITE;
/*!40000 ALTER TABLE `dashboard_configs` DISABLE KEYS */;
/*!40000 ALTER TABLE `dashboard_configs` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `data_quality_issues`
--

DROP TABLE IF EXISTS `data_quality_issues`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `data_quality_issues` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `source` varchar(40) NOT NULL,
  `row_ref` varchar(80) DEFAULT NULL,
  `rule` varchar(80) NOT NULL,
  `detail` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_data_quality_issues_source` (`source`),
  KEY `ix_data_quality_issues_rule` (`rule`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `data_quality_issues`
--

LOCK TABLES `data_quality_issues` WRITE;
/*!40000 ALTER TABLE `data_quality_issues` DISABLE KEYS */;
/*!40000 ALTER TABLE `data_quality_issues` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `departments`
--

DROP TABLE IF EXISTS `departments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `departments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `head_doctor_id` int(11) DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_departments_name` (`name`),
  KEY `head_doctor_id` (`head_doctor_id`),
  CONSTRAINT `departments_ibfk_1` FOREIGN KEY (`head_doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `departments`
--

LOCK TABLES `departments` WRITE;
/*!40000 ALTER TABLE `departments` DISABLE KEYS */;
INSERT INTO `departments` VALUES (1,'Cardiology','Heart and cardiovascular care',1,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(2,'Orthopedics','Bones, joints and sports injuries',2,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(3,'Pediatrics','Child and infant care',3,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(4,'Dermatology','Skin, hair and nail care',4,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(5,'General Medicine','General outpatient care',5,1,'2026-10-05 23:55:40','2026-10-05 23:55:41'),(6,'ENT','Ear, nose and throat care',6,1,'2026-10-05 23:55:40','2026-10-05 23:55:41');
/*!40000 ALTER TABLE `departments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `diagnoses`
--

DROP TABLE IF EXISTS `diagnoses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `diagnoses` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `record_id` int(11) DEFAULT NULL,
  `doctor_id` int(11) NOT NULL,
  `name` varchar(160) NOT NULL,
  `notes` text DEFAULT NULL,
  `diagnosed_on` date NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `record_id` (`record_id`),
  KEY `ix_diagnoses_patient_id` (`patient_id`),
  KEY `ix_diagnoses_diagnosed_on` (`diagnosed_on`),
  KEY `ix_diagnoses_name` (`name`),
  KEY `ix_diagnoses_doctor_id` (`doctor_id`),
  CONSTRAINT `diagnoses_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `diagnoses_ibfk_2` FOREIGN KEY (`record_id`) REFERENCES `medical_records` (`id`),
  CONSTRAINT `diagnoses_ibfk_3` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `diagnoses`
--

LOCK TABLES `diagnoses` WRITE;
/*!40000 ALTER TABLE `diagnoses` DISABLE KEYS */;
/*!40000 ALTER TABLE `diagnoses` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `dispensing_records`
--

DROP TABLE IF EXISTS `dispensing_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `dispensing_records` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `prescription_id` int(11) NOT NULL,
  `medicine_id` int(11) NOT NULL,
  `batch_id` int(11) NOT NULL,
  `quantity` int(11) NOT NULL,
  `dispensed_by` int(11) NOT NULL,
  `dispensed_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `medicine_id` (`medicine_id`),
  KEY `batch_id` (`batch_id`),
  KEY `dispensed_by` (`dispensed_by`),
  KEY `ix_dispensing_records_prescription_id` (`prescription_id`),
  CONSTRAINT `dispensing_records_ibfk_1` FOREIGN KEY (`prescription_id`) REFERENCES `prescriptions` (`id`),
  CONSTRAINT `dispensing_records_ibfk_2` FOREIGN KEY (`medicine_id`) REFERENCES `medicines` (`id`),
  CONSTRAINT `dispensing_records_ibfk_3` FOREIGN KEY (`batch_id`) REFERENCES `medicine_batches` (`id`),
  CONSTRAINT `dispensing_records_ibfk_4` FOREIGN KEY (`dispensed_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `dispensing_records`
--

LOCK TABLES `dispensing_records` WRITE;
/*!40000 ALTER TABLE `dispensing_records` DISABLE KEYS */;
/*!40000 ALTER TABLE `dispensing_records` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `doctor_leaves`
--

DROP TABLE IF EXISTS `doctor_leaves`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `doctor_leaves` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `doctor_id` int(11) NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `reason` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_doctor_leaves_doctor_id` (`doctor_id`),
  CONSTRAINT `doctor_leaves_ibfk_1` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `doctor_leaves`
--

LOCK TABLES `doctor_leaves` WRITE;
/*!40000 ALTER TABLE `doctor_leaves` DISABLE KEYS */;
/*!40000 ALTER TABLE `doctor_leaves` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `doctor_schedules`
--

DROP TABLE IF EXISTS `doctor_schedules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `doctor_schedules` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `doctor_id` int(11) NOT NULL,
  `weekday` int(11) NOT NULL,
  `start_time` varchar(5) NOT NULL,
  `end_time` varchar(5) NOT NULL,
  `slot_minutes` int(11) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_doctor_schedules_doctor_id` (`doctor_id`),
  CONSTRAINT `doctor_schedules_ibfk_1` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=61 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `doctor_schedules`
--

LOCK TABLES `doctor_schedules` WRITE;
/*!40000 ALTER TABLE `doctor_schedules` DISABLE KEYS */;
INSERT INTO `doctor_schedules` VALUES (1,1,0,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(2,1,0,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(3,1,1,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(4,1,1,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(5,1,2,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(6,1,2,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(7,1,3,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(8,1,3,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(9,1,4,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(10,1,4,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(11,2,0,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(12,2,0,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(13,2,1,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(14,2,1,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(15,2,2,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(16,2,2,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(17,2,3,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(18,2,3,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(19,2,4,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(20,2,4,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(21,3,0,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(22,3,0,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(23,3,1,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(24,3,1,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(25,3,2,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(26,3,2,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(27,3,3,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(28,3,3,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(29,3,4,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(30,3,4,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(31,4,0,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(32,4,0,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(33,4,1,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(34,4,1,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(35,4,2,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(36,4,2,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(37,4,3,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(38,4,3,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(39,4,4,'09:00','13:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(40,4,4,'14:00','17:00',20,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(41,5,0,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(42,5,0,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(43,5,1,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(44,5,1,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(45,5,2,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(46,5,2,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(47,5,3,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(48,5,3,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(49,5,4,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(50,5,4,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(51,6,0,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(52,6,0,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(53,6,1,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(54,6,1,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(55,6,2,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(56,6,2,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(57,6,3,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(58,6,3,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(59,6,4,'09:00','13:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(60,6,4,'14:00','17:00',20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41');
/*!40000 ALTER TABLE `doctor_schedules` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `doctors`
--

DROP TABLE IF EXISTS `doctors`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `doctors` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `doctor_id` varchar(16) NOT NULL,
  `department_id` int(11) DEFAULT NULL,
  `specialization` varchar(120) DEFAULT NULL,
  `experience_years` int(11) DEFAULT NULL,
  `is_available` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `ix_doctors_doctor_id` (`doctor_id`),
  KEY `ix_doctors_department_id` (`department_id`),
  CONSTRAINT `doctors_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`),
  CONSTRAINT `doctors_ibfk_2` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `doctors`
--

LOCK TABLES `doctors` WRITE;
/*!40000 ALTER TABLE `doctors` DISABLE KEYS */;
INSERT INTO `doctors` VALUES (1,2,'VMH-D-000001',1,'Interventional Cardiology',18,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(2,3,'VMH-D-000002',2,'Joint Replacement',12,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(3,4,'VMH-D-000003',3,'Neonatology',9,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(4,5,'VMH-D-000004',4,'Clinical Dermatology',7,1,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(5,6,'VMH-D-000005',5,'Internal Medicine',15,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(6,7,'VMH-D-000006',6,'Otolaryngology',6,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(7,17,'VMH-D-000008',NULL,'Cardiology',NULL,1,'2026-10-09 22:49:13','2026-10-09 22:49:13'),(11,23,'VMH-D-000016',NULL,'General',NULL,1,'2026-10-09 23:17:30','2026-10-09 23:17:30');
/*!40000 ALTER TABLE `doctors` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `id_counters`
--

DROP TABLE IF EXISTS `id_counters`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `id_counters` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(64) NOT NULL,
  `value` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_id_counter_name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=607 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `id_counters`
--

LOCK TABLES `id_counters` WRITE;
/*!40000 ALTER TABLE `id_counters` DISABLE KEYS */;
INSERT INTO `id_counters` VALUES (1,'user',16),(2,'admin',7),(3,'doctor',8),(4,'nurse',9),(5,'pharmacist',10),(6,'patient_2026',11),(7,'appointment_20261005',45),(8,'prescription_20261005',2),(9,'appointment_20261006',85),(13,'appointment_20261007',65),(17,'appointment_20261009',110),(20,'appointment_20261020',205),(26,'prescription_20261020',31),(27,'report_20261020',32),(535,'regression_counter_test',40),(558,'stress_counter_test',40);
/*!40000 ALTER TABLE `id_counters` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `inventory_transactions`
--

DROP TABLE IF EXISTS `inventory_transactions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `inventory_transactions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `medicine_id` int(11) NOT NULL,
  `batch_id` int(11) DEFAULT NULL,
  `tx_type` varchar(20) NOT NULL,
  `quantity` int(11) NOT NULL,
  `reason` varchar(255) DEFAULT NULL,
  `performed_by` int(11) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `batch_id` (`batch_id`),
  KEY `performed_by` (`performed_by`),
  KEY `ix_inventory_transactions_created_at` (`created_at`),
  KEY `ix_inventory_transactions_tx_type` (`tx_type`),
  KEY `ix_inventory_transactions_medicine_id` (`medicine_id`),
  CONSTRAINT `inventory_transactions_ibfk_1` FOREIGN KEY (`medicine_id`) REFERENCES `medicines` (`id`),
  CONSTRAINT `inventory_transactions_ibfk_2` FOREIGN KEY (`batch_id`) REFERENCES `medicine_batches` (`id`),
  CONSTRAINT `inventory_transactions_ibfk_3` FOREIGN KEY (`performed_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `inventory_transactions`
--

LOCK TABLES `inventory_transactions` WRITE;
/*!40000 ALTER TABLE `inventory_transactions` DISABLE KEYS */;
/*!40000 ALTER TABLE `inventory_transactions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `medical_records`
--

DROP TABLE IF EXISTS `medical_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `medical_records` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `appointment_id` int(11) DEFAULT NULL,
  `doctor_id` int(11) NOT NULL,
  `symptoms` text DEFAULT NULL,
  `observations` text DEFAULT NULL,
  `doctor_notes` text DEFAULT NULL,
  `advice` text DEFAULT NULL,
  `follow_up_date` date DEFAULT NULL,
  `is_draft` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `appointment_id` (`appointment_id`),
  KEY `ix_medical_records_patient_id` (`patient_id`),
  KEY `ix_medical_records_doctor_id` (`doctor_id`),
  CONSTRAINT `medical_records_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `medical_records_ibfk_2` FOREIGN KEY (`appointment_id`) REFERENCES `appointments` (`id`),
  CONSTRAINT `medical_records_ibfk_3` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medical_records`
--

LOCK TABLES `medical_records` WRITE;
/*!40000 ALTER TABLE `medical_records` DISABLE KEYS */;
/*!40000 ALTER TABLE `medical_records` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `medical_reports`
--

DROP TABLE IF EXISTS `medical_reports`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `medical_reports` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `report_id` varchar(24) NOT NULL,
  `patient_id` int(11) NOT NULL,
  `uploaded_by` int(11) NOT NULL,
  `title` varchar(160) NOT NULL,
  `report_type` varchar(60) DEFAULT NULL,
  `stored_path` varchar(255) NOT NULL,
  `mime_type` varchar(80) DEFAULT NULL,
  `report_date` date NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_medical_reports_report_id` (`report_id`),
  KEY `uploaded_by` (`uploaded_by`),
  KEY `ix_medical_reports_report_type` (`report_type`),
  KEY `ix_medical_reports_report_date` (`report_date`),
  KEY `ix_medical_reports_patient_id` (`patient_id`),
  CONSTRAINT `medical_reports_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `medical_reports_ibfk_2` FOREIGN KEY (`uploaded_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medical_reports`
--

LOCK TABLES `medical_reports` WRITE;
/*!40000 ALTER TABLE `medical_reports` DISABLE KEYS */;
/*!40000 ALTER TABLE `medical_reports` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `medicine_batches`
--

DROP TABLE IF EXISTS `medicine_batches`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `medicine_batches` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `medicine_id` int(11) NOT NULL,
  `batch_no` varchar(60) NOT NULL,
  `quantity` int(11) NOT NULL,
  `mfg_date` date DEFAULT NULL,
  `expiry_date` date NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_medicine_batch` (`medicine_id`,`batch_no`),
  KEY `ix_medicine_batches_medicine_id` (`medicine_id`),
  KEY `ix_medicine_batches_expiry_date` (`expiry_date`),
  CONSTRAINT `medicine_batches_ibfk_1` FOREIGN KEY (`medicine_id`) REFERENCES `medicines` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=17 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medicine_batches`
--

LOCK TABLES `medicine_batches` WRITE;
/*!40000 ALTER TABLE `medicine_batches` DISABLE KEYS */;
INSERT INTO `medicine_batches` VALUES (1,1,'BATCH-1A',70,NULL,'2027-11-29'),(2,1,'BATCH-1B',30,NULL,'2026-12-19'),(3,2,'BATCH-2A',90,NULL,'2027-11-29'),(4,2,'BATCH-2B',50,NULL,'2026-12-19'),(5,3,'BATCH-3A',65,NULL,'2027-11-29'),(6,3,'BATCH-3B',25,NULL,'2026-12-19'),(7,4,'BATCH-4A',60,NULL,'2027-11-29'),(8,4,'BATCH-4B',20,NULL,'2026-12-19'),(9,5,'BATCH-5A',55,NULL,'2027-11-29'),(10,5,'BATCH-5B',15,NULL,'2026-12-19'),(11,6,'BATCH-6A',58,NULL,'2027-11-29'),(12,6,'BATCH-6B',18,NULL,'2026-12-19'),(13,7,'BATCH-7A',62,NULL,'2027-11-29'),(14,7,'BATCH-7B',22,NULL,'2026-12-19'),(15,8,'BATCH-8A',50,NULL,'2027-11-29'),(16,8,'BATCH-8B',10,NULL,'2026-12-19');
/*!40000 ALTER TABLE `medicine_batches` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `medicines`
--

DROP TABLE IF EXISTS `medicines`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `medicines` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `generic_name` varchar(160) DEFAULT NULL,
  `manufacturer` varchar(120) DEFAULT NULL,
  `supplier` varchar(120) DEFAULT NULL,
  `category` varchar(80) DEFAULT NULL,
  `purchase_price` float NOT NULL,
  `selling_price` float NOT NULL,
  `minimum_stock_level` int(11) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_medicines_category` (`category`),
  KEY `ix_medicines_generic_name` (`generic_name`),
  KEY `ix_medicines_name` (`name`),
  KEY `ix_medicines_supplier` (`supplier`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `medicines`
--

LOCK TABLES `medicines` WRITE;
/*!40000 ALTER TABLE `medicines` DISABLE KEYS */;
INSERT INTO `medicines` VALUES (1,'Amoxicillin 500mg','Amoxicillin','Vighnaharta Remedies','MediSupply Co','Antibiotic',6,12,30,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(2,'Paracetamol 650mg','Paracetamol','Vighnaharta Remedies','MediSupply Co','Analgesic',2,5,50,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(3,'Atorvastatin 10mg','Atorvastatin','Vighnaharta Remedies','MediSupply Co','Cardio',9,18,25,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(4,'Metformin 500mg','Metformin','Vighnaharta Remedies','MediSupply Co','Diabetes',4,9,20,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(5,'Cetirizine 10mg','Cetirizine','Vighnaharta Remedies','MediSupply Co','Antihistamine',3,7,15,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(6,'Omeprazole 20mg','Omeprazole','Vighnaharta Remedies','MediSupply Co','Gastro',5,11,18,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(7,'Ibuprofen 400mg','Ibuprofen','Vighnaharta Remedies','MediSupply Co','Analgesic',4,8,22,1,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(8,'Azithromycin 500mg','Azithromycin','Vighnaharta Remedies','MediSupply Co','Antibiotic',12,24,10,1,'2026-10-05 23:55:41','2026-10-05 23:55:41');
/*!40000 ALTER TABLE `medicines` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ml_predictions`
--

DROP TABLE IF EXISTS `ml_predictions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `ml_predictions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `appointment_id` int(11) NOT NULL,
  `model_version` varchar(32) NOT NULL,
  `probability` float NOT NULL,
  `band` varchar(16) NOT NULL,
  `factors` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`factors`)),
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_ml_predictions_appointment_id` (`appointment_id`),
  KEY `ix_ml_predictions_model_version` (`model_version`),
  KEY `ix_ml_predictions_band` (`band`),
  CONSTRAINT `ml_predictions_ibfk_1` FOREIGN KEY (`appointment_id`) REFERENCES `appointments` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ml_predictions`
--

LOCK TABLES `ml_predictions` WRITE;
/*!40000 ALTER TABLE `ml_predictions` DISABLE KEYS */;
/*!40000 ALTER TABLE `ml_predictions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `model_registry`
--

DROP TABLE IF EXISTS `model_registry`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `model_registry` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `version` varchar(32) NOT NULL,
  `task` varchar(40) NOT NULL,
  `metrics` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`metrics`)),
  `status` varchar(16) NOT NULL,
  `trained_by` int(11) DEFAULT NULL,
  `trained_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_model_registry_version` (`version`),
  KEY `trained_by` (`trained_by`),
  KEY `ix_model_registry_status` (`status`),
  CONSTRAINT `model_registry_ibfk_1` FOREIGN KEY (`trained_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `model_registry`
--

LOCK TABLES `model_registry` WRITE;
/*!40000 ALTER TABLE `model_registry` DISABLE KEYS */;
INSERT INTO `model_registry` VALUES (1,'noshow-20261005-185508','no_show','{\"accuracy\": 0.71, \"precision\": 0.4602, \"recall\": 0.486, \"f1\": 0.4727, \"roc_auc\": 0.6797, \"confusion_matrix\": [[232, 61], [55, 52]], \"n_rows\": 2000, \"positive_rate\": 0.2685, \"trained_at\": \"2026-10-05T18:55:08.007274Z\"}','archived',1,'2026-10-06 00:25:08'),(2,'noshow-20261005-185707','no_show','{\"accuracy\": 0.71, \"precision\": 0.4602, \"recall\": 0.486, \"f1\": 0.4727, \"roc_auc\": 0.6797, \"confusion_matrix\": [[232, 61], [55, 52]], \"n_rows\": 2000, \"positive_rate\": 0.2685, \"trained_at\": \"2026-10-05T18:57:07.738264Z\"}','active',1,'2026-10-05 18:57:07');
/*!40000 ALTER TABLE `model_registry` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `notifications`
--

DROP TABLE IF EXISTS `notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `notifications` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `title` varchar(160) NOT NULL,
  `body` varchar(500) NOT NULL,
  `category` varchar(40) DEFAULT NULL,
  `link` varchar(255) DEFAULT NULL,
  `is_read` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_notifications_is_read` (`is_read`),
  KEY `ix_notifications_user_id` (`user_id`),
  KEY `ix_notifications_created_at` (`created_at`),
  KEY `ix_notifications_category` (`category`),
  CONSTRAINT `notifications_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `notifications`
--

LOCK TABLES `notifications` WRITE;
/*!40000 ALTER TABLE `notifications` DISABLE KEYS */;
INSERT INTO `notifications` VALUES (1,12,'Appointment confirmed','Your cardiology appointment is confirmed.','appointment',NULL,0,'2026-10-05 23:55:42');
/*!40000 ALTER TABLE `notifications` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `nurses`
--

DROP TABLE IF EXISTS `nurses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `nurses` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `nurse_id` varchar(16) NOT NULL,
  `ward` varchar(64) DEFAULT NULL,
  `shift` varchar(32) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `ix_nurses_nurse_id` (`nurse_id`),
  CONSTRAINT `nurses_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `nurses`
--

LOCK TABLES `nurses` WRITE;
/*!40000 ALTER TABLE `nurses` DISABLE KEYS */;
INSERT INTO `nurses` VALUES (1,8,'VMH-N-000001','ICU','Morning','2026-10-05 23:55:41','2026-10-05 23:55:41'),(2,9,'VMH-N-000002','General Ward','Evening','2026-10-05 23:55:41','2026-10-05 23:55:41'),(3,21,'VMH-N-000004','W1',NULL,'2026-10-09 22:53:11','2026-10-09 22:53:11');
/*!40000 ALTER TABLE `nurses` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `nursing_notes`
--

DROP TABLE IF EXISTS `nursing_notes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `nursing_notes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `nurse_id` int(11) NOT NULL,
  `note` text NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `nurse_id` (`nurse_id`),
  KEY `ix_nursing_notes_patient_id` (`patient_id`),
  CONSTRAINT `nursing_notes_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `nursing_notes_ibfk_2` FOREIGN KEY (`nurse_id`) REFERENCES `nurses` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `nursing_notes`
--

LOCK TABLES `nursing_notes` WRITE;
/*!40000 ALTER TABLE `nursing_notes` DISABLE KEYS */;
INSERT INTO `nursing_notes` VALUES (1,1,1,'Patient comfortable overnight. BP slightly elevated at 6 AM.','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `nursing_notes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `otp_codes`
--

DROP TABLE IF EXISTS `otp_codes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `otp_codes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `code_hash` varchar(64) NOT NULL,
  `purpose` varchar(32) NOT NULL,
  `expires_at` datetime NOT NULL,
  `attempts` int(11) NOT NULL,
  `used` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `ix_otp_codes_user_id` (`user_id`),
  CONSTRAINT `otp_codes_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `otp_codes`
--

LOCK TABLES `otp_codes` WRITE;
/*!40000 ALTER TABLE `otp_codes` DISABLE KEYS */;
/*!40000 ALTER TABLE `otp_codes` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `patient_assignments`
--

DROP TABLE IF EXISTS `patient_assignments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `patient_assignments` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `nurse_id` int(11) DEFAULT NULL,
  `doctor_id` int(11) DEFAULT NULL,
  `role` varchar(16) NOT NULL,
  `condition_status` varchar(16) NOT NULL,
  `condition_remarks` varchar(255) DEFAULT NULL,
  `assigned_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_patient_nurse_role` (`patient_id`,`nurse_id`,`role`),
  KEY `ix_patient_assignments_nurse_id` (`nurse_id`),
  KEY `ix_patient_assignments_patient_id` (`patient_id`),
  KEY `ix_patient_assignments_doctor_id` (`doctor_id`),
  CONSTRAINT `patient_assignments_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `patient_assignments_ibfk_2` FOREIGN KEY (`nurse_id`) REFERENCES `nurses` (`id`),
  CONSTRAINT `patient_assignments_ibfk_3` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `patient_assignments`
--

LOCK TABLES `patient_assignments` WRITE;
/*!40000 ALTER TABLE `patient_assignments` DISABLE KEYS */;
/*!40000 ALTER TABLE `patient_assignments` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `patients`
--

DROP TABLE IF EXISTS `patients`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `patients` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `patient_id` varchar(24) NOT NULL,
  `date_of_birth` datetime DEFAULT NULL,
  `gender` varchar(16) DEFAULT NULL,
  `blood_group` varchar(8) DEFAULT NULL,
  `address` varchar(255) DEFAULT NULL,
  `emergency_contact` varchar(60) DEFAULT NULL,
  `allergies` varchar(255) DEFAULT NULL,
  `chronic_conditions` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `ix_patients_patient_id` (`patient_id`),
  CONSTRAINT `patients_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `patients`
--

LOCK TABLES `patients` WRITE;
/*!40000 ALTER TABLE `patients` DISABLE KEYS */;
INSERT INTO `patients` VALUES (1,12,'VMH-P-2026-000001','1980-04-10 00:00:00','Male','B+','1 Lake View Road, Bengaluru','901111110',NULL,'Hypertension','2026-10-05 23:55:41','2026-10-05 23:55:41'),(2,13,'VMH-P-2026-000002','1985-05-11 00:00:00','Female','O+','2 Lake View Road, Bengaluru','911111111','Penicillin',NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(3,14,'VMH-P-2026-000003','1990-06-12 00:00:00','Male','A+','3 Lake View Road, Bengaluru','921111112',NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(4,15,'VMH-P-2026-000004','1995-07-13 00:00:00','Female','AB+','4 Lake View Road, Bengaluru','931111113',NULL,'Diabetes','2026-10-05 23:55:41','2026-10-05 23:55:41'),(5,16,'VMH-P-2026-000005','2000-08-14 00:00:00','Male','B-','5 Lake View Road, Bengaluru','941111114',NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41');
/*!40000 ALTER TABLE `patients` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pharmacists`
--

DROP TABLE IF EXISTS `pharmacists`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `pharmacists` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `pharmacist_id` varchar(16) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `user_id` (`user_id`),
  UNIQUE KEY `ix_pharmacists_pharmacist_id` (`pharmacist_id`),
  CONSTRAINT `pharmacists_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pharmacists`
--

LOCK TABLES `pharmacists` WRITE;
/*!40000 ALTER TABLE `pharmacists` DISABLE KEYS */;
INSERT INTO `pharmacists` VALUES (1,10,'VMH-PH-000001','2026-10-05 23:55:41','2026-10-05 23:55:41'),(2,11,'VMH-PH-000002','2026-10-05 23:55:41','2026-10-05 23:55:41');
/*!40000 ALTER TABLE `pharmacists` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `prescription_items`
--

DROP TABLE IF EXISTS `prescription_items`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `prescription_items` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `prescription_id` int(11) NOT NULL,
  `medicine_id` int(11) NOT NULL,
  `dosage` varchar(60) DEFAULT NULL,
  `frequency` varchar(60) DEFAULT NULL,
  `duration_days` int(11) DEFAULT NULL,
  `quantity` int(11) NOT NULL,
  `instructions` varchar(255) DEFAULT NULL,
  `quantity_dispensed` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `ix_prescription_items_medicine_id` (`medicine_id`),
  KEY `ix_prescription_items_prescription_id` (`prescription_id`),
  CONSTRAINT `prescription_items_ibfk_1` FOREIGN KEY (`prescription_id`) REFERENCES `prescriptions` (`id`) ON DELETE CASCADE,
  CONSTRAINT `prescription_items_ibfk_2` FOREIGN KEY (`medicine_id`) REFERENCES `medicines` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `prescription_items`
--

LOCK TABLES `prescription_items` WRITE;
/*!40000 ALTER TABLE `prescription_items` DISABLE KEYS */;
INSERT INTO `prescription_items` VALUES (1,1,1,'1 capsule','Three times a day',5,15,NULL,0),(2,1,2,'1 tablet','Twice a day',5,10,NULL,0);
/*!40000 ALTER TABLE `prescription_items` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `prescriptions`
--

DROP TABLE IF EXISTS `prescriptions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `prescriptions` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `prescription_id` varchar(24) NOT NULL,
  `patient_id` int(11) NOT NULL,
  `doctor_id` int(11) NOT NULL,
  `appointment_id` int(11) DEFAULT NULL,
  `record_id` int(11) DEFAULT NULL,
  `status` enum('ISSUED','PARTIALLY_DISPENSED','DISPENSED','CANCELLED') NOT NULL,
  `notes` varchar(255) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_prescriptions_prescription_id` (`prescription_id`),
  KEY `appointment_id` (`appointment_id`),
  KEY `record_id` (`record_id`),
  KEY `ix_prescriptions_status` (`status`),
  KEY `ix_prescriptions_doctor_id` (`doctor_id`),
  KEY `ix_prescriptions_patient_id` (`patient_id`),
  CONSTRAINT `prescriptions_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `prescriptions_ibfk_2` FOREIGN KEY (`doctor_id`) REFERENCES `doctors` (`id`),
  CONSTRAINT `prescriptions_ibfk_3` FOREIGN KEY (`appointment_id`) REFERENCES `appointments` (`id`),
  CONSTRAINT `prescriptions_ibfk_4` FOREIGN KEY (`record_id`) REFERENCES `medical_records` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `prescriptions`
--

LOCK TABLES `prescriptions` WRITE;
/*!40000 ALTER TABLE `prescriptions` DISABLE KEYS */;
INSERT INTO `prescriptions` VALUES (1,'RX-20261005-0001',1,1,NULL,NULL,'ISSUED','Take after food','2026-10-05 23:55:42','2026-10-05 23:55:42'),(2,'RX-20261005-0002',2,2,NULL,NULL,'ISSUED',NULL,'2026-10-05 23:55:42','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `prescriptions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `refresh_tokens`
--

DROP TABLE IF EXISTS `refresh_tokens`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `refresh_tokens` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `token_hash` varchar(64) NOT NULL,
  `expires_at` datetime NOT NULL,
  `revoked` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_hash` (`token_hash`),
  KEY `ix_refresh_tokens_user_id` (`user_id`),
  CONSTRAINT `refresh_tokens_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=165 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `refresh_tokens`
--

LOCK TABLES `refresh_tokens` WRITE;
/*!40000 ALTER TABLE `refresh_tokens` DISABLE KEYS */;
INSERT INTO `refresh_tokens` VALUES (1,1,'3225e0d03a899162f588be8dc377d9c2170f2e7b3d40227bb8e3134276e02468','2026-10-12 18:26:13',0,'2026-10-05 23:56:13'),(2,10,'c3630c1d4e2c5f2c1b59a41a47ea8f3b303ef17c1876f07e3bd9901fb0e9b247','2026-10-12 18:26:13',0,'2026-10-05 23:56:13'),(3,12,'632f11488eeb8835044a2f9d9495243121db68a1ae436d720c8038708e9b88d8','2026-10-12 18:26:13',0,'2026-10-05 23:56:13'),(4,8,'f381106511b9a635a4ae197a9da78b91f322cbd431cab03af5d9bd2332bfd2fe','2026-10-12 18:26:29',0,'2026-10-05 23:56:29'),(5,12,'88d54527fb0489d9b7b79a18aac0846e436c5997751d0ba30880a2ee8544c4be','2026-10-12 18:26:30',0,'2026-10-05 23:56:30'),(6,1,'5a80aeb4f34634f0312fc966f78ee8091b7a11864344d5616625fe058f6d33b4','2026-10-12 18:26:46',0,'2026-10-05 23:56:46'),(7,1,'a86f87e96955a18a438e10b1ef0f19b6034735e58722fdbf1c1821f6a5f3150f','2026-10-12 18:26:47',0,'2026-10-05 23:56:47'),(8,12,'afd65496cba1a5ad6f646ac9da797a38ec25ec13e3f18fe84ffe69ae02fb0367','2026-10-12 18:26:48',0,'2026-10-05 23:56:48'),(9,2,'41e5657ce5cca1d0ab5199dcc79cf6e6dc21854c5acca1a59b15214426c8302d','2026-10-12 18:26:48',0,'2026-10-05 23:56:48'),(10,8,'9de44249151cf368eef9790343a906553656ad1df7ca6a5cf5758d324141b3d1','2026-10-12 18:26:48',0,'2026-10-05 23:56:48'),(11,10,'a37609dc405de45def9ee35d6f67b4c62530016759f250d322dfca7cf712df3a','2026-10-12 18:26:48',0,'2026-10-05 23:56:48'),(12,1,'fb8863e6025788d9874ca8bf3dfdd435781c07afc01ac5600ec5871162d0563b','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(13,1,'5417fbebe7b54d6729d4689bc5c3b084453e09521f712e9462c7117bf3e9d4cf','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(14,12,'1158ce6762e2fabc19b0427aa95ae90237dd04f72ede02d28b8bd056c6ea97dd','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(15,2,'cd4d80c7c77820bb0f7ee5e85b506b831710627bd6f6da94703678d05c6a0561','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(16,8,'b67a7015630bc6edb876ccaa33dad59ebf83c3b78aba19e13df54626c0298720','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(17,10,'a5f8e9b922d552d5b40ebe20e7fdc63a6372c989912857b8371ce98347ad7554','2026-10-12 18:29:09',0,'2026-10-05 23:59:09'),(18,1,'e0f0595e7d267febc4007f6721fd764d203e136f67cab949a782174750c7d26e','2026-10-12 18:47:21',0,'2026-10-06 00:17:21'),(19,1,'29dbefbc7ba3da0a12d923311dec8c78b0f7fbf8a81151509da4ac40656ba1f4','2026-10-12 18:47:22',0,'2026-10-06 00:17:22'),(20,12,'6654ec3e4ebeb7f29e703901487ca78d37cae5480da440447ee88aeaa74d1faa','2026-10-12 18:47:22',0,'2026-10-06 00:17:22'),(21,2,'c09a339d9287c7ba36c9298461d9da279b13c298f159086ea988401d1333eb4e','2026-10-12 18:47:22',0,'2026-10-06 00:17:22'),(22,8,'f806336ea1894cb5add51014437b717a6060ba5ed822a7043addc606d194749d','2026-10-12 18:47:22',0,'2026-10-06 00:17:22'),(23,10,'5bf9c745285149dc259a645e4d5fc5725c0d3cb3fa996990f67525806866abbc','2026-10-12 18:47:22',0,'2026-10-06 00:17:22'),(24,1,'858affcabc303b49631a661f3f1047ff93df0899243aac312fbc2676666d0bc4','2026-10-12 18:47:58',0,'2026-10-06 00:17:58'),(25,1,'6ee64e31fe295374f7016b57f3e785f55ea8ff705d6bf28ab2606a1c3c9675f2','2026-10-12 18:47:59',0,'2026-10-06 00:17:59'),(26,12,'846ff801277aa53f4b3108bda08328bd1624750a42838581837d5fee4ebd83eb','2026-10-12 18:47:59',0,'2026-10-06 00:17:59'),(27,2,'84238f3414fb9f1adbb0294911701bd68ab24351a4f7d8bdac0f447f43399a93','2026-10-12 18:47:59',0,'2026-10-06 00:17:59'),(28,8,'9ad5f4230ff3135e4801bb090f018427cfe683d05056813e6ea3465d34c1ee1a','2026-10-12 18:47:59',0,'2026-10-06 00:17:59'),(29,10,'36408ece000267a26b3d7e2583d1303b380c131b79f3a48ff82b4770339114a5','2026-10-12 18:47:59',0,'2026-10-06 00:17:59'),(30,1,'2ab5d936de3cd5e00cf5c359dd93ed374fcf8b60cf435b9add4dd78713c2fc49','2026-10-12 18:50:06',0,'2026-10-06 00:20:06'),(31,1,'8b167c22b48e206949ed399b33f0cc611a1a10787d5c03540a1463bbcda453b0','2026-10-12 18:50:06',0,'2026-10-06 00:20:06'),(32,12,'9e29bd7ef49823daca23ff0999b9413380ba12a4f9fc40952bb6b0fcffbb3a2f','2026-10-12 18:50:06',0,'2026-10-06 00:20:06'),(33,2,'7272655b32cbaca23403de1256f2159d0eb3516e445dd081803d6aa3c4c87670','2026-10-12 18:50:06',0,'2026-10-06 00:20:06'),(34,8,'3c4acf2c2f6cb87bdd32fa4cb218e1474f29235c360cd2645a75388a4a3095aa','2026-10-12 18:50:07',0,'2026-10-06 00:20:07'),(35,10,'fa1d0ed178f969fe4641526a30d6ff02498919d1485f7cd5d1cb9526fde476c6','2026-10-12 18:50:07',0,'2026-10-06 00:20:07'),(36,1,'c1d9a223cab53f9a2d5c0cc16c24c7a84bdf6e1f0f84f273886bfaacd231f50c','2026-10-12 18:50:42',0,'2026-10-06 00:20:42'),(37,1,'7c38f35b43af75d68c8f16137dc2914193205e6ff61fd3a285af7a86dac7d0fa','2026-10-12 18:51:10',0,'2026-10-06 00:21:10'),(38,1,'adb712cfbf081a5b92c9709d577994b3e2b1ab803c30a352f51c0e44a0ea01d1','2026-10-12 18:53:17',0,'2026-10-06 00:23:17'),(39,1,'020edd3224151eaa0dda2e086f200797b9c608c95f0d32e6f7f84eb917e6588b','2026-10-12 18:54:55',0,'2026-10-06 00:24:55'),(40,1,'1e19d3ef667136298c6b42c4253e71df82a278bf320de14352e025e06aa738bf','2026-10-12 18:56:11',0,'2026-10-06 00:26:11'),(41,1,'256ffa38337003a7e22e511cf7bab3f600fe2d79636e940311a2f7626f456f05','2026-10-12 18:57:05',0,'2026-10-06 00:27:05'),(42,1,'052a9785f6507d5a4b4e78b80e416229f158d2eeefdcdb44ba05dc92ef2b3589','2026-10-12 18:57:37',0,'2026-10-06 00:27:37'),(43,1,'41fcec31aa13169daef03533f7481ffb0e991beee27a8ed739a7d28afea170c2','2026-10-12 18:57:46',0,'2026-10-06 00:27:46'),(44,1,'ff2f78604e2954d7c9a6aaff7121f8dbfbcaee51d05f160db159d44096118412','2026-10-12 18:58:17',0,'2026-10-06 00:28:17'),(45,1,'aebed21ac90ba82d8fac271baa39e7e9b64e711a4d0af39b444ce17ee085cf25','2026-10-12 18:58:21',0,'2026-10-06 00:28:21'),(46,1,'9fd47afed7b8a98f434f369a8e06a4b75814e07c442fdff28bf365596894fad0','2026-10-12 18:58:22',0,'2026-10-06 00:28:22'),(47,12,'f0e480f969e648321206d0cb127101e08a09563a60e6c4eef1382ee0ce5674e0','2026-10-12 18:58:22',0,'2026-10-06 00:28:22'),(48,2,'e4662631259caa73a804418409b5fe2df558d5512db4daec83df7ff33844762e','2026-10-12 18:58:22',0,'2026-10-06 00:28:22'),(49,8,'efbce7d36e6cc71a0c3561545ee33ab0270ec5ec845a6166d7c8f90d06aab6b3','2026-10-12 18:58:22',0,'2026-10-06 00:28:22'),(50,10,'02646f8084d7fa60e220fce3136fa5f78fcb70f59b6aba00b94e07a2a6e174a7','2026-10-12 18:58:22',0,'2026-10-06 00:28:22'),(51,12,'ceb7edea81d451d69186fe1e50650df6a43d8d7b0e709e76f1c6a489cef2f8a5','2026-10-12 18:58:53',0,'2026-10-06 00:28:53'),(52,2,'edbc237642fc59cf5b84e7eb685cfb423e9cd55d219e7f8b762a1c91c3860771','2026-10-12 18:58:54',0,'2026-10-06 00:28:54'),(53,8,'0ae8e5a325568233710a57084b4d3e12c375ceb2cafaba5dfcf3295e14e1a142','2026-10-12 18:58:54',0,'2026-10-06 00:28:54'),(54,10,'348323d28c22aab8b4d140228b1efc32ba1868c881c5d88d3a3f28d6f002022e','2026-10-12 18:58:54',0,'2026-10-06 00:28:54'),(55,12,'a6da9c0fa208de98dae7b13712feb3c55e42d0871d8917179152a5ff52ca6c09','2026-10-12 18:59:02',0,'2026-10-06 00:29:02'),(56,12,'862d97186aadf56fe196a463d3eab06aa4b56de1480666cde347c54f46bd65e6','2026-10-12 19:00:17',0,'2026-10-06 00:30:17'),(57,12,'6f4f54eb6026151a810ffc9efbfa4d5894e062125a98f16ee26221e79054a021','2026-10-12 19:00:31',0,'2026-10-06 00:30:31'),(58,1,'04c010798d6133cdfacc50acb9cc2dd01c3dd7a6ab891ee1c00f81ad7315f5ac','2026-10-12 19:00:45',0,'2026-10-06 00:30:45'),(59,1,'12ef8cf321425e6b8994787634d531992f5fb146a0ebda340efb838b81bdf56a','2026-10-12 19:00:45',0,'2026-10-06 00:30:45'),(60,12,'46bfdbdb3170a89bb43d98cb78af79f8e62f8c89692127ae6e93fa5e4dd8148a','2026-10-12 19:00:46',0,'2026-10-06 00:30:46'),(61,2,'86eff878fef1275480c7e7a8a513cdfc725300377ef063b515a3d2d78f2a7d06','2026-10-12 19:00:46',0,'2026-10-06 00:30:46'),(62,8,'335aa99cb101d79f5db8204ace57db4a42e8c61e7cffd2cfb15aeba3742634fe','2026-10-12 19:00:46',0,'2026-10-06 00:30:46'),(63,10,'ea5924d607f8c48280f1b4db3736276024ff78f6860319e0945d6194fe0f08bc','2026-10-12 19:00:46',0,'2026-10-06 00:30:46'),(64,1,'d8550b0720f9e0226c9e1ccb61889111eb626a06a058837932581a1aac34644b','2026-10-12 19:01:49',0,'2026-10-06 00:31:49'),(65,2,'5a77072320940ef79c2f7d22b705ae20dcd401e84aa686cb6c2774f7b0a34158','2026-10-12 19:02:31',0,'2026-10-06 00:32:31'),(66,12,'bbf3f41e99aff4196f56bdaaa360cbbaf5fe742a253518a244d7349e6b8a7890','2026-10-12 19:03:17',1,'2026-10-06 00:33:17'),(67,12,'6f1b4554be013df2e4b797c61c0420688d65a98e22578175331e15c252fc93fa','2026-10-13 15:36:07',0,'2026-10-06 21:06:07'),(68,12,'15e15e416996e5ac61850bae60fb84d10c48886ec59fed1c7b72b0af14d240f6','2026-10-13 18:37:06',1,'2026-10-07 00:07:06'),(69,1,'bb80a306e0ee04f4db2f6f022025ff5920d14def71773d8ea1fcb6197352d37f','2026-10-13 19:29:08',0,'2026-10-07 00:59:08'),(70,1,'7280f9af39f81d63d8494e5ef2d9b41eb407c4aa6df7dfcfff3173dceb0623e1','2026-10-13 19:29:47',0,'2026-10-07 00:59:47'),(71,1,'7755437c88470d3df53dccf27b6fbef2087adbe67e93b87739858c278387c3fc','2026-10-13 19:29:49',0,'2026-10-07 00:59:49'),(72,12,'f56d7e1aaa34775a2bed0f2ff31a58e46f49775dbffe1d7f1e8d0b4eee464dca','2026-10-13 19:29:49',0,'2026-10-07 00:59:49'),(73,2,'7507d71b086a8217d269c0dc4de752f5d922cc9da0f69482956b5b81368fecd8','2026-10-13 19:29:49',0,'2026-10-07 00:59:49'),(74,8,'ce982785bf6631c042ecc43a9a411bfa9e59da5d93ce0e23ded99d53d8795160','2026-10-13 19:29:49',0,'2026-10-07 00:59:49'),(75,10,'172d9de4a7e8915e5fc6837f3ad882f39b94c409c0955ea039bcbc707ccac8ab','2026-10-13 19:29:49',0,'2026-10-07 00:59:49'),(76,1,'1265cafc0f6106a8dca78f54bdb21ee265d8b8357642aa576b01bfbd5ee979eb','2026-10-13 19:32:58',0,'2026-10-07 01:02:58'),(77,1,'99842c54b047e0e707bf9c6046a134f6fba477f3f01c493b6b3dbf7e1465abac','2026-10-13 19:32:59',0,'2026-10-07 01:02:59'),(78,12,'37ced69d0228c9e4b87f6cab182df04d7a7c04ee6dac41d0ad4c7164b5b8f57f','2026-10-13 19:32:59',0,'2026-10-07 01:02:59'),(79,2,'bf24544792c1a6616d2ab4c7ee1fef1a74081ccb5193113f075c07b14535c40a','2026-10-13 19:32:59',0,'2026-10-07 01:02:59'),(80,8,'50237dadef73e735f0f64f706703ad78b684d8562e6153cd5607b22c7b9ce93a','2026-10-13 19:32:59',0,'2026-10-07 01:02:59'),(81,10,'771a7f3d5a33f9948f479a659080c9923dda5409b1c9f6a517680df01ef989f2','2026-10-13 19:32:59',0,'2026-10-07 01:02:59'),(82,1,'4c5d49b56ec705b0b74455489175b2f05dd4ed7c4dff754dca513df1d93c16a4','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(83,1,'cd349a991a9deca0a8095219f3b850076ab73d0451b1b23a802a8f4bf7dcabd5','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(84,12,'8ee00776f853e6f3f8f83c46efb3acbd1740cb5a26b96d96672e91bd7db4789d','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(85,2,'bd7a31dfe959591bb918e363c2980e1aa0ceb94758733eccafba323e407ee2e2','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(86,8,'cfa6db9572f6d5db5447ae4c55d5c87dba55f2daa2237529c73fbc5263ae9a5b','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(87,10,'29954300d0d9de5ff43faf6c102fbd28f82e9f2472a3a6800b490e2c25b6803f','2026-10-13 19:39:20',0,'2026-10-07 01:09:20'),(88,12,'cbbbe82e59fefa2b26e48a22ab1958a0b637c9305c899127cd2af80710d419bc','2026-10-13 19:39:46',0,'2026-10-07 01:09:46'),(89,1,'38072be13af8fedb6e369e1fcc6a26d4d07df33a87eae723b2931e1567cef54c','2026-10-13 19:40:02',0,'2026-10-07 01:10:03'),(90,8,'1703bb3649d9adbf6c09980b5f0cbdecab9197530454778cf650a437141e0e72','2026-10-14 03:57:29',0,'2026-10-07 09:27:29'),(91,1,'a81f2c2a5039db682f73119e104c7b1aec6d7189e3dc2f4fdbafb1d419f4f0a8','2026-10-14 03:57:48',0,'2026-10-07 09:27:48'),(92,12,'a85d9025a42ec2c3abe382589c898a8a2585ed682fe3aa94ceaf140248832844','2026-10-14 03:59:07',0,'2026-10-07 09:29:07'),(93,2,'9f222212577a5ca14dda7b9f2c06c908413eaa3212b3a41b9837ca5b8c021724','2026-10-14 03:59:39',0,'2026-10-07 09:29:39'),(94,1,'493ee0da16a4e62fcc728d244ad68f0c617afc327fc40bb24c049fd132abc75a','2026-10-16 13:17:46',0,'2026-10-09 18:47:46'),(95,1,'12540d86e2de0736301470a2dfa703c65534e817ff09c0541f11090a791ac16b','2026-10-16 13:17:47',0,'2026-10-09 18:47:47'),(96,12,'f077feab04b7d5f30e3fc463a0add33bd4943a93b9998dc72d38821b90a700d5','2026-10-16 13:17:47',0,'2026-10-09 18:47:47'),(97,2,'18e2281be1d777c5a53f23df00df15aae23f67467ceba2c9a8c88f8456d50c29','2026-10-16 13:17:47',0,'2026-10-09 18:47:47'),(98,8,'0a12e91d2b266a73d2a33633946dd405b619818a9c38aa26b2480157c3bbc4f5','2026-10-16 13:17:47',0,'2026-10-09 18:47:47'),(99,10,'0061f32ec6a1a712b9deff40402e78d047789adb41346cefd9dead6648a1707f','2026-10-16 13:17:47',0,'2026-10-09 18:47:47'),(100,1,'6e0c2fd56fe669258cf685365e3df2d1d810704c88a0c1be0afdd5f143210630','2026-10-16 13:17:58',0,'2026-10-09 18:47:58'),(101,1,'3df5603dacf26ff7260fdc126711bf7df6520828dd5e7e63c41ace67416627cc','2026-10-16 13:17:58',0,'2026-10-09 18:47:58'),(102,12,'eedf08d6d5058876e233d3778b1130326084d221e71bbbab22ca0d27a3686021','2026-10-16 13:17:58',0,'2026-10-09 18:47:58'),(103,2,'38243501ba2c4934b83a5c830b4bcd57dc8e1229dc4924b022f6319a9fe6ed93','2026-10-16 13:17:58',0,'2026-10-09 18:47:58'),(104,8,'602d7224427c881e69ab61611e8cf77117ca7991a6a8ac5c61a68e460f28c0de','2026-10-16 13:17:58',0,'2026-10-09 18:47:58'),(105,10,'0fc46967e0f004b84807ba0f0bebac251f0d48445330557805b519f2156456f9','2026-10-16 13:17:59',0,'2026-10-09 18:47:59'),(106,1,'5706bd98ca73aa45db67aeabbd9c7d56a77167c0d92278c10a1e287846147a33','2026-10-16 13:18:54',0,'2026-10-09 18:48:54'),(107,12,'b627ecedc628c744d970ca915656d8e23e68eff2be8f7ec939707bfd4a673d1c','2026-10-16 13:18:54',0,'2026-10-09 18:48:54'),(108,2,'4c2e7f2461c8736a63c7b704ae5356a66a3a84f13ce35efb3a91a4ab13f4d30e','2026-10-16 13:19:06',0,'2026-10-09 18:49:06'),(109,8,'d3024b8db5e3ccbe253b0e4dc98564ec4281d21aee02d86c149aaaf6952d1fb4','2026-10-16 13:19:06',0,'2026-10-09 18:49:06'),(110,10,'2e3289c19fc44a9edc96a6535ef57e5818b52a3fa1f44bb2637fa3d4e208554d','2026-10-16 13:19:06',0,'2026-10-09 18:49:06'),(111,12,'7244ab8bb521c1ecc386cbdd85c2fb2afca675b79539081c91aa155a891679c7','2026-10-16 13:27:15',0,'2026-10-09 18:57:15'),(112,1,'131dac17496ffcbfe96fd6fd741b40448e508996939d1625f9d9bc33756ef9aa','2026-10-16 13:27:29',0,'2026-10-09 18:57:29'),(113,1,'0bc2216f5d10a2f429dbfe944e74c15ddc6724d8d60d2c92d208e304386fbb66','2026-10-16 13:28:00',0,'2026-10-09 18:58:00'),(114,1,'3791d72c10a737685752a8b679c0787e40e06f849c38a64fbdf1fa368c3675b7','2026-10-16 17:12:47',0,'2026-10-09 22:42:47'),(115,1,'44303b96df1453799d21b8d6035f7f7d8320d9242c2e4b9c3be1c4900ca0a4c1','2026-10-16 17:12:48',0,'2026-10-09 22:42:48'),(116,12,'e93848126ba15e7cef8e2b93e13210e92082ee4a16f63e0394e862240a6f3e49','2026-10-16 17:12:48',0,'2026-10-09 22:42:48'),(117,2,'425d436568a0f8e9b9b58467e1b79d59d759e71a8a4dbb8a67dd450ac5d1b45a','2026-10-16 17:12:48',0,'2026-10-09 22:42:48'),(118,8,'2393e5abc8717e78e96c518a30c9ff6c44891eac7e8f4c42c3a94fab43158000','2026-10-16 17:12:48',0,'2026-10-09 22:42:48'),(119,10,'a8928a166fb6b9853ede1aefd45928455a4648c8d8765680023dcc3cf246585f','2026-10-16 17:12:48',0,'2026-10-09 22:42:48'),(120,1,'130485a6b72240508bdf167c793c2ad787c0e841bdc6c29fc4a7bace2d9aaa13','2026-10-16 17:18:45',0,'2026-10-09 22:48:45'),(121,1,'d01561fde163b4c3fd7a1ff2ff327a3e258ae78d8e9501f97d354bce896f3e18','2026-10-16 17:18:57',0,'2026-10-09 22:48:57'),(122,1,'750b8ed2c3893182ba99fd014cfe07f9540a7b08f53f51a8e794829b176536c2','2026-10-16 17:19:13',0,'2026-10-09 22:49:13'),(123,17,'12be1336c331a47071be2fcd27ed9862ce19ea9511a3a55d73b12a3ef8aaaa69','2026-10-16 17:19:14',0,'2026-10-09 22:49:14'),(124,1,'14d14055e4d0765fe6ecde941a254319aa2ab2574df55f2a09f5fb2830c108da','2026-10-16 17:20:42',0,'2026-10-09 22:50:42'),(125,1,'59180f367e07171eeab40621a8afcf50b337da72ce01e8a476467189f74d3b68','2026-10-16 17:22:12',0,'2026-10-09 22:52:12'),(126,1,'0ec7f4e8c82401710a8f5c4a65399f4c5492058e1a80d4b90bd86cd7e124672f','2026-10-16 17:22:13',0,'2026-10-09 22:52:13'),(127,12,'dde65ac433aa1a58ded6fdc21783de005a6733666f9c55bda77b585d1bf9ca95','2026-10-16 17:22:13',0,'2026-10-09 22:52:13'),(128,2,'9f05ec7f162e23d0ad25aa8ddb86afa2c5cf18dae22756d8c309ed1bbcf9892a','2026-10-16 17:22:13',0,'2026-10-09 22:52:13'),(129,8,'48636068ba3da92fd580984b43b71d7a71953e1b2b5cd5f408d3dfc617811ecf','2026-10-16 17:22:13',0,'2026-10-09 22:52:13'),(130,10,'b77f8d696f33609814580eb0e96bba0415d5fc9cb61bfb202144e26c4d8ec65e','2026-10-16 17:22:13',0,'2026-10-09 22:52:13'),(131,1,'5316d41bcdf12e14819d80174538cf459f342ddcc60b6511a670151a34d5dfce','2026-10-16 17:22:33',0,'2026-10-09 22:52:33'),(132,1,'e7768adf88177aecf738950859f3ce7308128b81838bd9df80ed3265ba817a22','2026-10-16 17:22:33',0,'2026-10-09 22:52:33'),(133,12,'79d7efe480c07619c489bec79d4d118cddb5758cb4500ab82e62cc46dbb2415b','2026-10-16 17:22:33',0,'2026-10-09 22:52:33'),(134,2,'12c7b8d605e6bdbdb06b985bfb3d273d1b442bbf4069b2005982c4ae40c56d0e','2026-10-16 17:22:33',0,'2026-10-09 22:52:33'),(135,8,'876048010389d9629c7b1ae7532c3df1236d0f62b5e1584022620110577cff94','2026-10-16 17:22:33',0,'2026-10-09 22:52:33'),(136,10,'d91ad86413baaecfef03dcae070967a9338e122a920c0d703d4886a3cb8160cc','2026-10-16 17:22:34',0,'2026-10-09 22:52:34'),(137,1,'d10ced77efff54a2ccddd066fcd87ebbdc7e716f16613340adcc369879c7b076','2026-10-16 17:23:10',0,'2026-10-09 22:53:10'),(138,1,'f824039229731487ef16b631faf3c85bbedbb436fd5337b4bb02685bbdaab3c4','2026-10-16 17:47:12',0,'2026-10-09 23:17:12'),(139,1,'4ed9e130955b69f22c914bd99c40a6da37b236034648d593e9c3fbc46372a7c0','2026-10-16 17:47:30',0,'2026-10-09 23:17:30'),(140,1,'a648561c34123168b72bfe6d7ea9ebcf11f023429ab362809bd8479c22e53de5','2026-10-16 17:48:17',0,'2026-10-09 23:18:17'),(141,1,'563a58d1739b70b6989103e0e2dca181ffc24bed0c5aec5a1a0d571140cb7d02','2026-10-27 15:11:13',0,'2026-10-20 20:41:13'),(142,1,'07091552c77c45d9ee5c75cf928242ec68f96f12b2fa8764f162c0c60004ec58','2026-10-27 15:11:18',0,'2026-10-20 20:41:18'),(143,12,'bbec23131019e995f31c7f5f4e4c7036d8fb01c589f829a01e37e29220c3afa8','2026-10-27 15:11:18',0,'2026-10-20 20:41:18'),(144,2,'dd5513a9b57c2f808da68b1e323c27f7bee229ab8e66c20ee9460be14b215c47','2026-10-27 15:11:18',0,'2026-10-20 20:41:18'),(145,8,'940c13ea795a91bb6661266c18a3f7686829f8264033f2de1edceadc9c613913','2026-10-27 15:11:18',0,'2026-10-20 20:41:18'),(146,10,'9d88fc7d937089f75e773b9d1b6380da463c0e4bc3a2786508e2cf1472387356','2026-10-27 15:11:19',0,'2026-10-20 20:41:19'),(147,1,'fe70cd781cce5878103729632510a86e0e47a2ce265d749213134e86094410d1','2026-10-27 15:16:01',0,'2026-10-20 20:46:01'),(148,1,'6038edb06b3c883f563cca75c21b14c870241f7ba90892dd9597867928e3d6fb','2026-10-27 15:16:02',0,'2026-10-20 20:46:02'),(149,12,'13ce6727fbaae589c6568b8ef7d819de8d120852d2e1da593baafb4a6980187e','2026-10-27 15:16:02',0,'2026-10-20 20:46:02'),(150,2,'7acbc6b0156e2dd21264687109a3be824750a184ebd128060fb813223c67e5fb','2026-10-27 15:16:02',0,'2026-10-20 20:46:02'),(151,8,'3eb1b6296bd55472fab5566c9827a6f3adc8b23bbb27e764fd4883fcf21e01af','2026-10-27 15:16:02',0,'2026-10-20 20:46:02'),(152,10,'6b39e3b7d205bb720e3ef0bf174381dc8165ab39cdf70d75d3d735584057eab2','2026-10-27 15:16:02',0,'2026-10-20 20:46:02'),(153,1,'7173b548406394219a7cc4f353c2847238ca928773b2d1e5b46ec842119f3d9d','2026-10-27 15:29:20',0,'2026-10-20 20:59:20'),(154,1,'01c289caa40f44649d66a41940c5504a3ec2e205ea0e45f48163742eddb4a44e','2026-10-27 15:29:20',0,'2026-10-20 20:59:21'),(155,12,'817f94f5d8d4ee9cf15b82ac354acdea0e15bfe714acda485302908885dd8e53','2026-10-27 15:29:21',0,'2026-10-20 20:59:21'),(156,2,'5d4f9e7a122bad31c9903e344513258d0ee097f9f28a5a2ddc631de8d6b0fea9','2026-10-27 15:29:21',0,'2026-10-20 20:59:21'),(157,8,'11a5082bab08ef609ff6c7ba2363923ff78df9111cac1f8c4d3789ac06d910b6','2026-10-27 15:29:21',0,'2026-10-20 20:59:21'),(158,10,'ef30cc0ee03183bdc4fb8cfdf2ea1e1c5bd49edf811e6d31ddec7d53547e2afa','2026-10-27 15:29:21',0,'2026-10-20 20:59:21'),(159,1,'7c5d2052a9531678c11ade4ea7a733d7a9283d85077073db40b13774c054f444','2026-10-27 15:34:17',0,'2026-10-20 21:04:17'),(160,1,'7647e25c6590ae588d39e98800f23ab5bbf88a87d616b6f6ca924b16688a00f2','2026-10-27 15:34:18',0,'2026-10-20 21:04:18'),(161,12,'16ba0a5ceb4ecdf880f9439296d1ff279bb759b824e96cfee157282a75bbe751','2026-10-27 15:34:18',0,'2026-10-20 21:04:18'),(162,2,'b4a660a4ebe97211e30e3f6e0eaa95083193d66edaa93339b5d7d4cc084fc0f4','2026-10-27 15:34:18',0,'2026-10-20 21:04:18'),(163,8,'4d914f6d3b679e0533acffd8b4565cdf4170bcef0b5d4535ba2cc5ae0b4e252a','2026-10-27 15:34:18',0,'2026-10-20 21:04:18'),(164,10,'03f6b3032e262444e940517d8df3fb8b0f2090594383416e988a810629de2c7d','2026-10-27 15:34:18',0,'2026-10-20 21:04:18');
/*!40000 ALTER TABLE `refresh_tokens` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `system_settings`
--

DROP TABLE IF EXISTS `system_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `system_settings` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `key` varchar(80) NOT NULL,
  `value` text NOT NULL,
  `group` varchar(40) DEFAULT NULL,
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_system_settings_key` (`key`),
  KEY `ix_system_settings_group` (`group`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `system_settings`
--

LOCK TABLES `system_settings` WRITE;
/*!40000 ALTER TABLE `system_settings` DISABLE KEYS */;
INSERT INTO `system_settings` VALUES (1,'hospital_name','Vighnaharta Multispeciality Hospital','general','2026-10-05 23:55:42'),(2,'appointment_slot_minutes','20','scheduling','2026-10-05 23:55:42'),(3,'emergency_number','112','general','2026-10-05 23:55:42'),(4,'visiting_hours','4:00 PM - 7:00 PM','general','2026-10-05 23:55:42'),(5,'chatbot_enabled','true','chatbot','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `system_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `users` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `public_id` varchar(24) NOT NULL,
  `username` varchar(64) NOT NULL,
  `email` varchar(120) DEFAULT NULL,
  `mobile` varchar(15) DEFAULT NULL,
  `password_hash` varchar(255) NOT NULL,
  `full_name` varchar(120) NOT NULL,
  `role` enum('PATIENT','DOCTOR','NURSE','PHARMACIST','ADMIN') NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `failed_login_attempts` int(11) NOT NULL,
  `locked_until` datetime DEFAULT NULL,
  `last_login_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_users_public_id` (`public_id`),
  UNIQUE KEY `ix_users_username` (`username`),
  UNIQUE KEY `ix_users_mobile` (`mobile`),
  UNIQUE KEY `ix_users_email` (`email`),
  KEY `ix_users_role` (`role`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'USR-00000001','admin1','admin@vmh.local','9000000001','$argon2id$v=19$m=65536,t=3,p=4$UMrZ+7835vx/j3EuBaC0tg$vLuV/RkZMOslwBqc87KqJiiW9FAa09rXqYvh4UMgSmw','Asha Verma','ADMIN',1,0,NULL,'2026-10-20 15:34:18','2026-10-05 23:55:40','2026-10-20 21:04:18'),(2,'USR-00000002','dr.mehta','dr.mehta@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$upcyhtD6XwshxDhn7L23Fg$sQ93MeNmbWt2qrt2k81MYDXoVUgyBoqEmD6sXKzvb6w','Dr. Rajesh Mehta','DOCTOR',1,0,NULL,'2026-10-20 15:34:18','2026-10-05 23:55:40','2026-10-20 21:04:18'),(3,'USR-00000003','dr.iyer','dr.iyer@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$3Dvn3FurNaZU6j0HoHTuvQ$Qbe1/Yk+LHc9bELHrin/fLBNgGfHd7NY7ydYZQf3QUs','Dr. Kavya Iyer','DOCTOR',1,0,NULL,NULL,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(4,'USR-00000004','dr.khan','dr.khan@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$gfBei3EOYSxl7D0HAIDwfg$I0iHPTYUfz2PSFDMgvElTxVD3XTjB4sm6Wx0S1ZzGZw','Dr. Imran Khan','DOCTOR',1,0,NULL,NULL,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(5,'USR-00000005','dr.rao','dr.rao@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$pxSiVKq1tlYqZWzNufd+Dw$PYMLqsgqcKT4Pu2hGxyyYVGIIx+9Zvwuph1KJFvXG3k','Dr. Sneha Rao','DOCTOR',1,0,NULL,NULL,'2026-10-05 23:55:40','2026-10-05 23:55:40'),(6,'USR-00000006','dr.das','dr.das@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$EqKU0tq7957zfs+Zk1IqRQ$NpMCYKxvB+7Mq1id6DJb1eCZ4cv3cmBh2sggURgMaZw','Dr. Amit Das','DOCTOR',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(7,'USR-00000007','dr.nair','dr.nair@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$slYKoZTS+n8PoXSuNQbgnA$p+yJng7hCO9C8d0B3aO88wkM1cJvKBUFwKU0PMitIac','Dr. Priya Nair','DOCTOR',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(8,'USR-00000008','nurse.meena','nurse.meena@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$P6dUipESgvDeO+ecc24NwQ$ki2Dfw6vDEQ7r3GvdyVgE9wP66ZysvcKiOZxxHH1O9k','Meena Pillai','NURSE',1,0,NULL,'2026-10-20 15:34:18','2026-10-05 23:55:41','2026-10-20 21:04:18'),(9,'USR-00000009','nurse.ravi','nurse.ravi@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$814LoXROKWWsNUYIofT+/w$tW0ajy7lY8vg6amMr7rNYaB4fmZoZbRXOR8kkdT++Dc','Ravi Kumar','NURSE',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(10,'USR-00000010','pharma.suresh','pharma.suresh@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$oJTS2pvTGuOc894bgxBCiA$lQEA1QrRXtMphWiaaIivaXztvaNizpUPNgexEGqdFC8','Suresh Gupta','PHARMACIST',1,0,NULL,'2026-10-20 15:34:18','2026-10-05 23:55:41','2026-10-20 21:04:18'),(11,'USR-00000011','pharma.amina','pharma.amina@vmh.local',NULL,'$argon2id$v=19$m=65536,t=3,p=4$H2OM8d67l9J6TwnBmHMOwQ$z4sKuETUIaI4ErRcPDKOpJN3XBLpaf1DNEVtsZDbiXY','Amina Sheikh','PHARMACIST',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(12,'USR-00000012','patient.ravi','patient.ravi@vmh.local','9000000000','$argon2id$v=19$m=65536,t=3,p=4$EsI451wrpTQGwDgnhNA6Zw$M1zZyjopHjI5uHaBuFDM/Pbx4zzpPLTpf0PdJWAeTsI','Ravi Teja','PATIENT',1,0,NULL,'2026-10-20 15:34:18','2026-10-05 23:55:41','2026-10-20 21:04:18'),(13,'USR-00000013','patient.anita','patient.anita@vmh.local','9100000001','$argon2id$v=19$m=65536,t=3,p=4$tbYWYsxZixGCkFJqDYFw7g$2fg1BF4bwEUVQ9n8+raFpq9Ho1y2xsV2gM5Uk6+eorc','Anita Deshmukh','PATIENT',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(14,'USR-00000014','patient.joseph','patient.joseph@vmh.local','9200000002','$argon2id$v=19$m=65536,t=3,p=4$cQ4hJIRw7t27F8LYuxdCyA$FdAqJs1+inWaB/KHWwaUjUNloQdNWhHAcW8fGlyaLlI','Joseph Mathew','PATIENT',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(15,'USR-00000015','patient.meera','patient.meera@vmh.local','9300000003','$argon2id$v=19$m=65536,t=3,p=4$UAqh9D6n1LoXwvg/59w7pw$BGLh0+U9nf5xqQnFuCmCLjdN/TEMkEcEEBCeq4/7iJg','Meera Nair','PATIENT',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(16,'USR-00000016','patient.arjun','patient.arjun@vmh.local','9400000004','$argon2id$v=19$m=65536,t=3,p=4$f895r1Uq5VwrpbS21vo/pw$WpD78yKDxpPraU/0zoDupx0qTpnXOcCHccVyh/y+Yk4','Arjun Sharma','PATIENT',1,0,NULL,NULL,'2026-10-05 23:55:41','2026-10-05 23:55:41'),(17,'VMH-D-000007','dr.livetest','dr.livetest@gmail.com','9999991111','$argon2id$v=19$m=65536,t=3,p=4$ohQiZCwlBOAcI8TYO0eo9Q$vmcLnJqf/chd2zZWB0KtJhSwizBHTSS74bSswJZvrSs','Dr Live Test','DOCTOR',1,0,NULL,'2026-10-09 17:19:13','2026-10-09 22:49:13','2026-10-09 22:49:14'),(21,'VMH-N-000003','nr.ff62d0',NULL,NULL,'$argon2id$v=19$m=65536,t=3,p=4$S6l1LqW0llLKuVcKwXjPOQ$ZxlT9UDCOtq2oOoTejis+nFLzf6ZUtRirrLVAICueek','Nurse Test','NURSE',1,0,NULL,NULL,'2026-10-09 22:53:11','2026-10-09 22:53:11'),(23,'VMH-D-000015','dr.live.1791568050','dr.live.1791568050@vmh.example.com','9800067690','$argon2id$v=19$m=65536,t=3,p=4$/l/LOYewltJ6j3HOGeMcQw$pmZwgGx6u2Dj/Zy3lWUG/iaLp4uRao3W9TEqQaVpGMQ','Dr. Live Test','DOCTOR',1,0,NULL,NULL,'2026-10-09 23:17:30','2026-10-09 23:17:30');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `vitals`
--

DROP TABLE IF EXISTS `vitals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8 */;
CREATE TABLE `vitals` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `patient_id` int(11) NOT NULL,
  `recorded_by` int(11) NOT NULL,
  `temperature_c` float DEFAULT NULL,
  `bp_systolic` int(11) DEFAULT NULL,
  `bp_diastolic` int(11) DEFAULT NULL,
  `heart_rate` int(11) DEFAULT NULL,
  `spo2` int(11) DEFAULT NULL,
  `respiratory_rate` int(11) DEFAULT NULL,
  `weight_kg` float DEFAULT NULL,
  `height_cm` float DEFAULT NULL,
  `bmi` float DEFAULT NULL,
  `blood_sugar` float DEFAULT NULL,
  `pain_level` int(11) DEFAULT NULL,
  `is_abnormal` tinyint(1) NOT NULL,
  `abnormal_reasons` varchar(255) DEFAULT NULL,
  `recorded_at` datetime NOT NULL,
  `created_at` datetime NOT NULL DEFAULT current_timestamp(),
  `updated_at` datetime NOT NULL DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `recorded_by` (`recorded_by`),
  KEY `ix_vitals_recorded_at` (`recorded_at`),
  KEY `ix_vitals_patient_id` (`patient_id`),
  CONSTRAINT `vitals_ibfk_1` FOREIGN KEY (`patient_id`) REFERENCES `patients` (`id`),
  CONSTRAINT `vitals_ibfk_2` FOREIGN KEY (`recorded_by`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `vitals`
--

LOCK TABLES `vitals` WRITE;
/*!40000 ALTER TABLE `vitals` DISABLE KEYS */;
INSERT INTO `vitals` VALUES (1,1,8,36.6,118,76,72,98,16,70.5,172,NULL,95,1,0,NULL,'2026-10-05 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(2,1,8,37.4,148,94,124,92,22,70.5,172,NULL,95,8,1,'heart rate outside 50–120, SpO₂ below 94%','2026-10-04 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(3,1,8,36.6,118,76,72,98,16,70.5,172,NULL,95,1,0,NULL,'2026-10-03 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(4,1,8,36.6,118,76,72,98,16,70.5,172,NULL,95,1,0,NULL,'2026-10-02 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(5,1,8,36.6,118,76,72,98,16,70.5,172,NULL,95,1,0,NULL,'2026-10-01 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(6,1,8,36.6,118,76,72,98,16,70.5,172,NULL,95,1,0,NULL,'2026-09-30 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(7,2,9,36.6,122,79,77,98,16,78.5,176,NULL,101,1,0,NULL,'2026-10-05 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(8,2,9,36.6,122,79,77,98,16,78.5,176,NULL,101,1,0,NULL,'2026-10-04 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(9,2,9,36.6,122,79,77,98,16,78.5,176,NULL,210,1,0,NULL,'2026-10-03 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(10,2,9,36.6,122,79,77,98,16,78.5,176,NULL,101,1,0,NULL,'2026-10-02 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(11,2,9,36.6,122,79,77,98,16,78.5,176,NULL,101,1,0,NULL,'2026-10-01 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42'),(12,2,9,36.6,122,79,77,98,16,78.5,176,NULL,101,1,0,NULL,'2026-09-30 18:25:42','2026-10-05 23:55:42','2026-10-05 23:55:42');
/*!40000 ALTER TABLE `vitals` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'vmh_hms'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-10-20 21:05:46
