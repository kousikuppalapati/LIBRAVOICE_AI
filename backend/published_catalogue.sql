CREATE TABLE book_copies (
	id INTEGER NOT NULL, 
	book_id INTEGER NOT NULL, 
	accession_number VARCHAR(64) NOT NULL, 
	availability_status VARCHAR(32) NOT NULL, 
	shelf_number VARCHAR(32) NOT NULL, 
	rack_number VARCHAR(32) NOT NULL, 
	floor VARCHAR(64) NOT NULL, 
	department VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(book_id) REFERENCES books (id) ON DELETE CASCADE
);
INSERT INTO "book_copies" VALUES(1,1,'LV-CIVIL-0001','AVAILABLE','S-01','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(2,1,'LV-CIVIL-0002','AVAILABLE','S-01','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(3,1,'LV-CIVIL-0003','ISSUED','S-01','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(4,1,'LV-CIVIL-0004','RESERVED','S-01','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(5,2,'LV-CIVIL-0005','AVAILABLE','S-02','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(6,2,'LV-CIVIL-0006','AVAILABLE','S-02','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(7,2,'LV-CIVIL-0007','AVAILABLE','S-02','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(8,2,'LV-CIVIL-0008','ISSUED','S-02','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(9,2,'LV-CIVIL-0009','ISSUED','S-02','R-01','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(10,3,'LV-CIVIL-0010','AVAILABLE','S-03','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(11,3,'LV-CIVIL-0011','ISSUED','S-03','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(12,3,'LV-CIVIL-0012','RESERVED','S-03','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(13,4,'LV-CIVIL-0013','AVAILABLE','S-04','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(14,4,'LV-CIVIL-0014','AVAILABLE','S-04','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(15,4,'LV-CIVIL-0015','ISSUED','S-04','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(16,4,'LV-CIVIL-0016','AVAILABLE','S-04','R-02','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(17,5,'LV-CIVIL-0017','ISSUED','S-05','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(18,5,'LV-CIVIL-0018','ISSUED','S-05','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(19,5,'LV-CIVIL-0019','RESERVED','S-05','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(20,6,'LV-CIVIL-0020','AVAILABLE','S-06','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(21,6,'LV-CIVIL-0021','AVAILABLE','S-06','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(22,6,'LV-CIVIL-0022','ISSUED','S-06','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(23,6,'LV-CIVIL-0023','RESERVED','S-06','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(24,6,'LV-CIVIL-0024','AVAILABLE','S-06','R-03','1st Floor','Civil Engineering');
INSERT INTO "book_copies" VALUES(25,7,'LV-MECH-0001','AVAILABLE','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(26,7,'LV-MECH-0002','AVAILABLE','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(27,7,'LV-MECH-0003','AVAILABLE','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(28,7,'LV-MECH-0004','ISSUED','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(29,7,'LV-MECH-0005','RESERVED','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(30,7,'LV-MECH-0006','AVAILABLE','S-01','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(31,8,'LV-MECH-0007','AVAILABLE','S-02','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(32,8,'LV-MECH-0008','ISSUED','S-02','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(33,8,'LV-MECH-0009','AVAILABLE','S-02','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(34,8,'LV-MECH-0010','RESERVED','S-02','R-04','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(35,9,'LV-MECH-0011','AVAILABLE','S-03','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(36,9,'LV-MECH-0012','AVAILABLE','S-03','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(37,9,'LV-MECH-0013','ISSUED','S-03','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(38,9,'LV-MECH-0014','ISSUED','S-03','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(39,10,'LV-MECH-0015','AVAILABLE','S-04','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(40,10,'LV-MECH-0016','ISSUED','S-04','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(41,10,'LV-MECH-0017','RESERVED','S-04','R-01','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(42,11,'LV-MECH-0018','AVAILABLE','S-05','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(43,11,'LV-MECH-0019','AVAILABLE','S-05','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(44,11,'LV-MECH-0020','AVAILABLE','S-05','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(45,11,'LV-MECH-0021','ISSUED','S-05','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(46,11,'LV-MECH-0022','AVAILABLE','S-05','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(47,12,'LV-MECH-0023','AVAILABLE','S-06','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(48,12,'LV-MECH-0024','ISSUED','S-06','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(49,12,'LV-MECH-0025','AVAILABLE','S-06','R-02','1st Floor','Mechanical Engineering');
INSERT INTO "book_copies" VALUES(50,13,'LV-DS-0001','AVAILABLE','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(51,13,'LV-DS-0002','AVAILABLE','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(52,13,'LV-DS-0003','AVAILABLE','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(53,13,'LV-DS-0004','ISSUED','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(54,13,'LV-DS-0005','RESERVED','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(55,13,'LV-DS-0006','AVAILABLE','S-01','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(56,14,'LV-DS-0007','AVAILABLE','S-02','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(57,14,'LV-DS-0008','AVAILABLE','S-02','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(58,14,'LV-DS-0009','ISSUED','S-02','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(59,14,'LV-DS-0010','RESERVED','S-02','R-03','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(60,15,'LV-DS-0011','AVAILABLE','S-03','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(61,15,'LV-DS-0012','ISSUED','S-03','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(62,15,'LV-DS-0013','ISSUED','S-03','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(63,15,'LV-DS-0014','RESERVED','S-03','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(64,15,'LV-DS-0015','AVAILABLE','S-03','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(65,16,'LV-DS-0016','AVAILABLE','S-04','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(66,16,'LV-DS-0017','AVAILABLE','S-04','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(67,16,'LV-DS-0018','ISSUED','S-04','R-04','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(68,17,'LV-DS-0019','AVAILABLE','S-05','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(69,17,'LV-DS-0020','RESERVED','S-05','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(70,17,'LV-DS-0021','ISSUED','S-05','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(71,18,'LV-DS-0022','AVAILABLE','S-06','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(72,18,'LV-DS-0023','AVAILABLE','S-06','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(73,18,'LV-DS-0024','AVAILABLE','S-06','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(74,18,'LV-DS-0025','ISSUED','S-06','R-01','2nd Floor','Data Science & Analytics');
INSERT INTO "book_copies" VALUES(75,19,'LV-IT-0001','AVAILABLE','S-01','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(76,19,'LV-IT-0002','AVAILABLE','S-01','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(77,19,'LV-IT-0003','ISSUED','S-01','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(78,19,'LV-IT-0004','RESERVED','S-01','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(79,19,'LV-IT-0005','AVAILABLE','S-01','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(80,20,'LV-IT-0006','AVAILABLE','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(81,20,'LV-IT-0007','AVAILABLE','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(82,20,'LV-IT-0008','AVAILABLE','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(83,20,'LV-IT-0009','ISSUED','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(84,20,'LV-IT-0010','ISSUED','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(85,20,'LV-IT-0011','RESERVED','S-02','R-02','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(86,21,'LV-IT-0012','AVAILABLE','S-03','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(87,21,'LV-IT-0013','ISSUED','S-03','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(88,21,'LV-IT-0014','AVAILABLE','S-03','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(89,21,'LV-IT-0015','RESERVED','S-03','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(90,22,'LV-IT-0016','AVAILABLE','S-04','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(91,22,'LV-IT-0017','AVAILABLE','S-04','R-03','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(92,23,'LV-IT-0018','AVAILABLE','S-05','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(93,23,'LV-IT-0019','ISSUED','S-05','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(94,23,'LV-IT-0020','AVAILABLE','S-05','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(95,23,'LV-IT-0021','ISSUED','S-05','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(96,24,'LV-IT-0022','AVAILABLE','S-06','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(97,24,'LV-IT-0023','AVAILABLE','S-06','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(98,24,'LV-IT-0024','RESERVED','S-06','R-04','2nd Floor','Information Technology');
INSERT INTO "book_copies" VALUES(99,25,'LV-AIML-0001','AVAILABLE','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(100,25,'LV-AIML-0002','AVAILABLE','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(101,25,'LV-AIML-0003','ISSUED','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(102,25,'LV-AIML-0004','RESERVED','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(103,25,'LV-AIML-0005','AVAILABLE','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(104,25,'LV-AIML-0006','ISSUED','S-01','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(105,26,'LV-AIML-0007','AVAILABLE','S-02','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(106,26,'LV-AIML-0008','ISSUED','S-02','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(107,26,'LV-AIML-0009','RESERVED','S-02','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(108,26,'LV-AIML-0010','AVAILABLE','S-02','R-01','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(109,27,'LV-AIML-0011','AVAILABLE','S-03','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(110,27,'LV-AIML-0012','AVAILABLE','S-03','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(111,27,'LV-AIML-0013','ISSUED','S-03','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(112,28,'LV-AIML-0014','AVAILABLE','S-04','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(113,28,'LV-AIML-0015','AVAILABLE','S-04','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(114,28,'LV-AIML-0016','RESERVED','S-04','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(115,28,'LV-AIML-0017','ISSUED','S-04','R-02','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(116,29,'LV-AIML-0018','AVAILABLE','S-05','R-03','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(117,29,'LV-AIML-0019','AVAILABLE','S-05','R-03','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(118,29,'LV-AIML-0020','ISSUED','S-05','R-03','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(119,30,'LV-AIML-0021','ISSUED','S-06','R-03','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(120,30,'LV-AIML-0022','RESERVED','S-06','R-03','3rd Floor','AI & Machine Learning');
INSERT INTO "book_copies" VALUES(121,31,'LV-MBA-0001','AVAILABLE','S-01','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(122,31,'LV-MBA-0002','AVAILABLE','S-01','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(123,31,'LV-MBA-0003','AVAILABLE','S-01','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(124,31,'LV-MBA-0004','ISSUED','S-01','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(125,32,'LV-MBA-0005','AVAILABLE','S-02','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(126,32,'LV-MBA-0006','AVAILABLE','S-02','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(127,32,'LV-MBA-0007','ISSUED','S-02','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(128,32,'LV-MBA-0008','RESERVED','S-02','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(129,32,'LV-MBA-0009','AVAILABLE','S-02','R-04','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(130,33,'LV-MBA-0010','AVAILABLE','S-03','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(131,33,'LV-MBA-0011','ISSUED','S-03','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(132,33,'LV-MBA-0012','AVAILABLE','S-03','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(133,33,'LV-MBA-0013','RESERVED','S-03','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(134,34,'LV-MBA-0014','AVAILABLE','S-04','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(135,34,'LV-MBA-0015','AVAILABLE','S-04','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(136,34,'LV-MBA-0016','ISSUED','S-04','R-01','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(137,35,'LV-MBA-0017','AVAILABLE','S-05','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(138,35,'LV-MBA-0018','AVAILABLE','S-05','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(139,35,'LV-MBA-0019','RESERVED','S-05','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(140,35,'LV-MBA-0020','AVAILABLE','S-05','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(141,36,'LV-MBA-0021','AVAILABLE','S-06','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(142,36,'LV-MBA-0022','ISSUED','S-06','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(143,36,'LV-MBA-0023','AVAILABLE','S-06','R-02','3rd Floor','Management Studies');
INSERT INTO "book_copies" VALUES(144,37,'LV-EEE-0001','AVAILABLE','S-01','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(145,37,'LV-EEE-0002','AVAILABLE','S-01','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(146,37,'LV-EEE-0003','ISSUED','S-01','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(147,37,'LV-EEE-0004','RESERVED','S-01','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(148,37,'LV-EEE-0005','AVAILABLE','S-01','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(149,38,'LV-EEE-0006','AVAILABLE','S-02','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(150,38,'LV-EEE-0007','ISSUED','S-02','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(151,38,'LV-EEE-0008','AVAILABLE','S-02','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(152,38,'LV-EEE-0009','ISSUED','S-02','R-03','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(153,39,'LV-EEE-0010','AVAILABLE','S-03','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(154,39,'LV-EEE-0011','AVAILABLE','S-03','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(155,39,'LV-EEE-0012','AVAILABLE','S-03','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(156,39,'LV-EEE-0013','RESERVED','S-03','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(157,40,'LV-EEE-0014','AVAILABLE','S-04','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(158,40,'LV-EEE-0015','ISSUED','S-04','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(159,40,'LV-EEE-0016','AVAILABLE','S-04','R-04','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(160,41,'LV-EEE-0017','AVAILABLE','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(161,41,'LV-EEE-0018','AVAILABLE','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(162,41,'LV-EEE-0019','ISSUED','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(163,41,'LV-EEE-0020','AVAILABLE','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(164,41,'LV-EEE-0021','RESERVED','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(165,41,'LV-EEE-0022','AVAILABLE','S-05','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(166,42,'LV-EEE-0023','AVAILABLE','S-06','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(167,42,'LV-EEE-0024','RESERVED','S-06','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(168,42,'LV-EEE-0025','ISSUED','S-06','R-01','Ground Floor','Electrical & Electronics');
INSERT INTO "book_copies" VALUES(169,43,'LV-ECE-0001','AVAILABLE','S-01','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(170,43,'LV-ECE-0002','AVAILABLE','S-01','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(171,43,'LV-ECE-0003','ISSUED','S-01','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(172,43,'LV-ECE-0004','AVAILABLE','S-01','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(173,43,'LV-ECE-0005','RESERVED','S-01','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(174,44,'LV-ECE-0006','AVAILABLE','S-02','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(175,44,'LV-ECE-0007','AVAILABLE','S-02','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(176,44,'LV-ECE-0008','AVAILABLE','S-02','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(177,44,'LV-ECE-0009','ISSUED','S-02','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(178,44,'LV-ECE-0010','AVAILABLE','S-02','R-02','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(179,45,'LV-ECE-0011','AVAILABLE','S-03','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(180,45,'LV-ECE-0012','ISSUED','S-03','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(181,45,'LV-ECE-0013','RESERVED','S-03','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(182,45,'LV-ECE-0014','AVAILABLE','S-03','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(183,46,'LV-ECE-0015','AVAILABLE','S-04','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(184,46,'LV-ECE-0016','AVAILABLE','S-04','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(185,46,'LV-ECE-0017','ISSUED','S-04','R-03','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(186,47,'LV-ECE-0018','AVAILABLE','S-05','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(187,47,'LV-ECE-0019','ISSUED','S-05','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(188,47,'LV-ECE-0020','AVAILABLE','S-05','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(189,47,'LV-ECE-0021','RESERVED','S-05','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(190,48,'LV-ECE-0022','AVAILABLE','S-06','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(191,48,'LV-ECE-0023','AVAILABLE','S-06','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(192,48,'LV-ECE-0024','ISSUED','S-06','R-04','Ground Floor','Electronics & Communication');
INSERT INTO "book_copies" VALUES(193,48,'LV-ECE-0025','AVAILABLE','S-06','R-04','Ground Floor','Electronics & Communication');
CREATE TABLE books (
	id INTEGER NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	author VARCHAR(255) NOT NULL, 
	isbn VARCHAR(32), 
	branch VARCHAR(32) NOT NULL, 
	category VARCHAR(120) NOT NULL, 
	publisher VARCHAR(180), 
	publication_year INTEGER, 
	description TEXT, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
INSERT INTO "books" VALUES(1,'Building Materials','S. K. Duggal','978-8122433791','CIVIL','Construction Materials','New Age International',2019,'Comprehensive textbook covering stones, bricks, cement, concrete, timber, and modern construction materials.','2026-12-09 09:09:04.350752');
INSERT INTO "books" VALUES(2,'Strength of Materials','R. K. Bansal','978-8131808146','CIVIL','Solid Mechanics','Laxmi Publications',2018,'Covers stress, strain, bending moments, torsion, and deflection of beams for civil and structural engineering.','2026-12-09 09:09:04.354182');
INSERT INTO "books" VALUES(3,'Structural Analysis','R. C. Hibbeler','978-0134610672','CIVIL','Structural Engineering','Pearson',2017,'Presents classical and matrix methods for analyzing statically determinate and indeterminate structures.','2026-12-09 09:09:04.355804');
INSERT INTO "books" VALUES(4,'Surveying (Vol. 1)','B. C. Punmia, Ashok Kumar Jain, Arun Kumar Jain','978-8170088530','CIVIL','Geomatics & Surveying','Laxmi Publications',2016,'Fundamental principles of chain surveying, compass surveying, leveling, and theodolite traversing.','2026-12-09 09:09:04.355804');
INSERT INTO "books" VALUES(5,'Fluid Mechanics','Frank M. White','978-1260258318','CIVIL','Hydraulics & Fluid Mechanics','McGraw-Hill',2021,'Covers fluid statics, integral and differential flow analysis, dimensional analysis, and pipe flow.','2026-12-09 09:09:04.357821');
INSERT INTO "books" VALUES(6,'Soil Mechanics and Foundations','B. C. Punmia, Ashok Kumar Jain, Arun Kumar Jain','978-8170087915','CIVIL','Geotechnical Engineering','Laxmi Publications',2017,'Covers soil classification, permeability, shear strength, consolidation, and foundation design principles.','2026-12-09 09:09:04.357821');
INSERT INTO "books" VALUES(7,'Engineering Thermodynamics','P. K. Nag','978-1259062568','MECH','Thermodynamics','McGraw-Hill',2017,'Covers laws of thermodynamics, entropy, exergy, vapor power cycles, and gas mixtures.','2026-12-09 09:09:04.357821');
INSERT INTO "books" VALUES(8,'Manufacturing Technology: Foundry, Forming and Welding','P. N. Rao','978-9353160500','MECH','Manufacturing','McGraw-Hill',2018,'Detailed coverage of casting processes, metal forming, sheet metal operations, and welding techniques.','2026-12-09 09:09:04.359969');
INSERT INTO "books" VALUES(9,'Theory of Machines','S. S. Rattan','978-9353166281','MECH','Kinematics & Dynamics','McGraw-Hill',2019,'Covers planar mechanisms, velocity and acceleration analysis, gears, cams, flywheels, and vibrations.','2026-12-09 09:09:04.359969');
INSERT INTO "books" VALUES(10,'Shigley''s Mechanical Engineering Design','Richard G. Budynas, J. Keith Nisbett','978-0073398204','MECH','Machine Design','McGraw-Hill',2020,'Industry-standard reference for failure theories, fatigue, shafts, fasteners, springs, and gear design.','2026-12-09 09:09:04.359969');
INSERT INTO "books" VALUES(11,'Fluid Mechanics and Hydraulic Machines','R. K. Bansal','978-8131808153','MECH','Fluid Machinery','Laxmi Publications',2018,'Explains fluid properties, kinematics, turbines, centrifugal pumps, and hydraulic systems.','2026-12-09 09:09:04.359969');
INSERT INTO "books" VALUES(12,'Heat and Mass Transfer','Yunus A. Cengel, Afshin J. Ghajar','978-0073398181','MECH','Thermal Engineering','McGraw-Hill',2020,'Covers conduction, convection, radiation, heat exchangers, and mass transfer fundamentals.','2026-12-09 09:09:04.363136');
INSERT INTO "books" VALUES(13,'Python for Data Analysis','Wes McKinney','978-1098104030','DS','Python Programming','O''Reilly Media',2022,'Practical guide to data wrangling, cleaning, and analysis using pandas, NumPy, and Jupyter.','2026-12-09 09:09:04.363136');
INSERT INTO "books" VALUES(14,'Data Science from Scratch','Joel Grus','978-1492041139','DS','Data Science','O''Reilly Media',2019,'Teaches core data science algorithms, statistics, and linear algebra from first principles in Python.','2026-12-09 09:09:04.363136');
INSERT INTO "books" VALUES(15,'Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow','Aurelien Geron','978-1098125974','DS','Machine Learning','O''Reilly Media',2022,'End-to-end machine learning projects covering regression, classification, ensembles, and neural networks.','2026-12-09 09:09:04.365345');
INSERT INTO "books" VALUES(16,'Practical Statistics for Data Scientists','Peter Bruce, Andrew Bruce, Peter Gedeck','978-1492072942','DS','Statistics','O''Reilly Media',2020,'Essential statistical concepts for data science including sampling, hypothesis testing, and regression.','2026-12-09 09:09:04.365345');
INSERT INTO "books" VALUES(17,'Data Mining: Concepts and Techniques','Jiawei Han, Jian Pei, Hanghang Tong','978-0128117606','DS','Data Mining','Morgan Kaufmann',2022,'Covers data preprocessing, frequent pattern mining, classification, clustering, and outlier detection.','2026-12-09 09:09:04.367988');
INSERT INTO "books" VALUES(18,'Python Programming: An Introduction to Computer Science','John M. Zelle','978-1590282755','DS','Python Programming','Franklin, Beedle & Associates',2016,'Clear introduction to problem solving, algorithms, data structures, and Python programming.','2026-12-09 09:09:04.367988');
INSERT INTO "books" VALUES(19,'Computer Networking: A Top-Down Approach','James F. Kurose, Keith W. Ross','978-0136681557','IT','Computer Networks','Pearson',2021,'Explores application, transport, network, and link layers using a modern top-down pedagogical approach.','2026-12-09 09:09:04.369076');
INSERT INTO "books" VALUES(20,'Operating System Concepts','Abraham Silberschatz, Peter Baer Galvin, Greg Gagne','978-1119800361','IT','Operating Systems','Wiley',2018,'Covers processes, threads, CPU scheduling, deadlocks, memory management, and file systems.','2026-12-09 09:09:04.370074');
INSERT INTO "books" VALUES(21,'Database System Concepts','Abraham Silberschatz, Henry F. Korth, S. Sudarshan','978-0078022159','IT','Database Management Systems','McGraw-Hill',2019,'Authoritative coverage of relational algebra, SQL, normalization, indexing, and transaction processing.','2026-12-09 09:09:04.370581');
INSERT INTO "books" VALUES(22,'Web Technologies: A Computer Science Perspective','Jeffrey C. Jackson','978-0131856035','IT','Web Technologies','Pearson',2007,'Covers HTTP, HTML, CSS, client-side scripting, server-side web applications, and web security.','2026-12-09 09:09:04.371588');
INSERT INTO "books" VALUES(23,'Software Engineering: A Practitioner''s Approach','Roger S. Pressman, Bruce R. Maxim','978-1259872976','IT','Software Engineering','McGraw-Hill',2019,'Covers agile development, requirements engineering, software architecture, testing, and quality assurance.','2026-12-09 09:09:04.371588');
INSERT INTO "books" VALUES(24,'Data Communications and Networking','Behrouz A. Forouzan','978-0073376226','IT','Computer Networks','McGraw-Hill',2012,'Detailed reference on physical signaling, switching, TCP/IP protocols, and network security.','2026-12-09 09:09:04.372588');
INSERT INTO "books" VALUES(25,'Artificial Intelligence: A Modern Approach','Stuart Russell, Peter Norvig','978-0134610993','AIML','Artificial Intelligence','Pearson',2020,'Definitive textbook on search, knowledge representation, probabilistic reasoning, planning, and AI agents.','2026-12-09 09:09:04.372588');
INSERT INTO "books" VALUES(26,'Deep Learning','Ian Goodfellow, Yoshua Bengio, Aaron Courville','978-0262035613','AIML','Deep Learning','MIT Press',2016,'Comprehensive mathematical and conceptual foundation for deep feedforward, convolutional, and recurrent networks.','2026-12-09 09:09:04.373588');
INSERT INTO "books" VALUES(27,'Pattern Recognition and Machine Learning','Christopher M. Bishop','978-0387310732','AIML','Pattern Recognition','Springer',2006,'Covers Bayesian probability, graphical models, kernel methods, and mixture models for pattern recognition.','2026-12-09 09:09:04.374588');
INSERT INTO "books" VALUES(28,'Speech and Language Processing','Daniel Jurafsky, James H. Martin','978-0131873216','AIML','Natural Language Processing','Pearson',2024,'Covers language models, transformers, syntactic parsing, semantics, and dialogue systems.','2026-12-09 09:09:04.374588');
INSERT INTO "books" VALUES(29,'Machine Learning','Tom M. Mitchell','978-0070428072','AIML','Machine Learning','McGraw-Hill',1997,'Classic introduction to decision trees, neural networks, Bayesian learning, and reinforcement learning.','2026-12-09 09:09:04.375588');
INSERT INTO "books" VALUES(30,'Reinforcement Learning: An Introduction','Richard S. Sutton, Andrew G. Barto','978-0262039246','AIML','Reinforcement Learning','MIT Press',2018,'Foundational text on Markov decision processes, temporal-difference learning, and policy gradient methods.','2026-12-09 09:09:04.375588');
INSERT INTO "books" VALUES(31,'Principles of Management','Harold Koontz, Heinz Weihrich','978-0070700727','MBA','Management','McGraw-Hill',2012,'Covers planning, organizing, staffing, leading, and controlling in modern global organizations.','2026-12-09 09:09:04.376588');
INSERT INTO "books" VALUES(32,'Marketing Management','Philip Kotler, Kevin Lane Keller','978-0133856460','MBA','Marketing','Pearson',2016,'Global standard textbook on brand equity, consumer behavior, market segmentation, and digital marketing.','2026-12-09 09:09:04.377588');
INSERT INTO "books" VALUES(33,'Financial Management: Theory & Practice','Prasanna Chandra','978-9353166526','MBA','Finance','McGraw-Hill',2019,'Covers capital budgeting, cost of capital, working capital management, and corporate valuation.','2026-12-09 09:09:04.377588');
INSERT INTO "books" VALUES(34,'Human Resource Management','Gary Dessler','978-0135172780','MBA','Human Resources','Pearson',2019,'Practical guide to recruitment, training, performance appraisal, compensation, and labor relations.','2026-12-09 09:09:04.378595');
INSERT INTO "books" VALUES(35,'Business Analytics','U. Dinesh Kumar','978-8126568772','MBA','Business Analytics','Wiley',2017,'Applies descriptive, predictive, and prescriptive analytics to business decision-making problems.','2026-12-09 09:09:04.378595');
INSERT INTO "books" VALUES(36,'Organizational Behavior','Stephen P. Robbins, Timothy A. Judge','978-0134729329','MBA','Organizational Studies','Pearson',2018,'Examines individual behavior, team dynamics, leadership, motivation, and organizational culture.','2026-12-09 09:09:04.379595');
INSERT INTO "books" VALUES(37,'Electrical Machinery','P. S. Bimbhra','978-8174091734','EEE','Electrical Machines','Khanna Publishers',2018,'Covers transformers, DC machines, synchronous machines, and induction motors in depth.','2026-12-09 09:09:04.379595');
INSERT INTO "books" VALUES(38,'Power System Analysis','Hadi Saadat','978-0984543861','EEE','Power Systems','PSA Publishing',2010,'Covers load flow analysis, symmetrical components, fault calculations, and power system stability.','2026-12-09 09:09:04.380595');
INSERT INTO "books" VALUES(39,'Control Systems Engineering','Norman S. Nise','978-1119474227','EEE','Control Systems','Wiley',2019,'Covers transfer functions, time-domain response, root locus, Bode plots, and state-space design.','2026-12-09 09:09:04.381595');
INSERT INTO "books" VALUES(40,'Power Electronics: Circuits, Devices & Applications','Muhammad H. Rashid','978-0133125900','EEE','Power Electronics','Pearson',2013,'Covers rectifiers, DC-DC converters, inverters, motor drives, and power semiconductor switches.','2026-12-09 09:09:04.381595');
INSERT INTO "books" VALUES(41,'Fundamentals of Electric Circuits','Charles K. Alexander, Matthew N. O. Sadiku','978-1260226409','EEE','Circuit Analysis','McGraw-Hill',2020,'Covers nodal and mesh analysis, circuit theorems, AC steady-state analysis, and Laplace transforms.','2026-12-09 09:09:04.382595');
INSERT INTO "books" VALUES(42,'Modern Power System Analysis','D. P. Kothari, I. J. Nagrath','978-9352600816','EEE','Power Systems','McGraw-Hill',2011,'Covers economic dispatch, automatic generation control, optimal power flow, and HVDC transmission.','2026-12-09 09:09:04.382595');
INSERT INTO "books" VALUES(43,'Electronic Devices and Circuit Theory','Robert L. Boylestad, Louis Nashelsky','978-0132622264','ECE','Electronic Devices','Pearson',2012,'Covers semiconductor diodes, BJTs, FETs, operational amplifiers, and small-signal amplifier circuits.','2026-12-09 09:09:04.384332');
INSERT INTO "books" VALUES(44,'Digital Design','M. Morris Mano, Michael D. Ciletti','978-0134549897','ECE','Digital Electronics','Pearson',2017,'Covers Boolean algebra, combinational and sequential logic design, registers, counters, and Verilog HDL.','2026-12-09 09:09:04.385407');
INSERT INTO "books" VALUES(45,'Signals and Systems','Alan V. Oppenheim, Alan S. Willsky, S. Hamid Nawab','978-0138147570','ECE','Signal Processing','Pearson',1996,'Foundational text on continuous-time and discrete-time signals, Fourier series, Laplace, and Z-transforms.','2026-12-09 09:09:04.385407');
INSERT INTO "books" VALUES(46,'Communication Systems','Simon Haykin, Michael Moher','978-0471697909','ECE','Communication Engineering','Wiley',2009,'Covers analog and digital modulation, random processes, noise analysis, and information theory.','2026-12-09 09:09:04.386788');
INSERT INTO "books" VALUES(47,'Microprocessor Architecture, Programming, and Applications with the 8085','Ramesh S. Gaonkar','978-8187972884','ECE','Microprocessors','Penram International',2013,'Covers microprocessor architecture, assembly language programming, memory interfacing, and interrupts.','2026-12-09 09:09:04.386788');
INSERT INTO "books" VALUES(48,'Microelectronic Circuits','Adel S. Sedra, Kenneth C. Smith','978-0190853464','ECE','Analog & Digital VLSI','Oxford University Press',2019,'Comprehensive reference on CMOS analog circuits, differential amplifiers, feedback, and digital logic.','2026-12-09 09:09:04.387800');
CREATE TABLE library_information (
	id INTEGER NOT NULL, 
	information_type VARCHAR(80) NOT NULL, 
	information_value TEXT NOT NULL, 
	PRIMARY KEY (id)
);
INSERT INTO "library_information" VALUES(1,'opening_hours','Monday to Saturday: 8:00 AM; Sunday (Reading Hall only): 10:00 AM.');
INSERT INTO "library_information" VALUES(2,'closing_hours','Monday to Friday: 8:00 PM; Saturday: 6:00 PM; Sunday: 4:00 PM. Extended to 10:00 PM during university examinations.');
INSERT INTO "library_information" VALUES(3,'borrowing_limits','Undergraduate students may borrow up to 4 books for 14 days. Postgraduate (MBA/M.Tech) students may borrow up to 6 books for 21 days. Reference-only copies must be used inside the library.');
INSERT INTO "library_information" VALUES(4,'library_rules','Carry a valid college ID card to issue or renew books. Maintain silence in reading zones, keep phones on silent mode, and return or renew books on or before the due date.');
INSERT INTO "library_information" VALUES(5,'fine_policy','Overdue books incur a late fee of Rs. 2 per day per book after the due date. Lost or damaged books must be replaced with the latest edition or paid at current catalog cost.');
INSERT INTO "library_information" VALUES(6,'holidays','The library remains closed on all gazetted national holidays, Republic Day (Jan 26), Independence Day (Aug 15), Gandhi Jayanti (Oct 2), and major institutional holidays.');
INSERT INTO "library_information" VALUES(7,'contact_information','Central Library Helpdesk: library@college.edu | Phone Ext: 4102 | Ground Floor Circulation Desk.');
