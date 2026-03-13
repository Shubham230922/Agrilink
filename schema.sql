-- =====================================================
-- 🌾 AGRILINK DATABASE – FINAL CLEAN WORKING SCHEMA
-- =====================================================

DROP TABLE IF EXISTS Feedback;
DROP TABLE IF EXISTS Payments;
DROP TABLE IF EXISTS Transactions;
DROP TABLE IF EXISTS Rentals;
DROP TABLE IF EXISTS MachineryRequests;
DROP TABLE IF EXISTS Orders;
DROP TABLE IF EXISTS Machinery;
DROP TABLE IF EXISTS Produce;
DROP TABLE IF EXISTS ProduceCategory;
DROP TABLE IF EXISTS Buyers;
DROP TABLE IF EXISTS Farmers;
DROP TABLE IF EXISTS Users;
DROP TABLE IF EXISTS DeliveryPartners;

-- =====================================================
-- 1️⃣ USERS TABLE
-- =====================================================
CREATE TABLE Users (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL CHECK(length(Name) > 2),
    Email TEXT DEFAULT '' CHECK(Email = '' OR Email LIKE '%@%'),
    Phone TEXT UNIQUE NOT NULL,
    Password TEXT NOT NULL CHECK(length(Password) >= 6),
    Location TEXT NOT NULL,
    Aadhar TEXT DEFAULT '' CHECK(Aadhar = '' OR length(Aadhar) = 12),
    Role TEXT NOT NULL CHECK(Role IN ('Farmer','Buyer','Admin'))
);

-- =====================================================
-- 2️⃣ FARMERS TABLE
-- =====================================================
CREATE TABLE Farmers (
    FarmerID INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID INTEGER NOT NULL UNIQUE,
    FarmType TEXT DEFAULT '',
    FarmSize TEXT DEFAULT '',
    BankUPI TEXT DEFAULT '',
    AadhaarPhoto TEXT,
    KisanCardPhoto TEXT,
    Address TEXT DEFAULT '',
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
);

-- =====================================================
-- 3️⃣ BUYERS TABLE
-- =====================================================
CREATE TABLE Buyers (
    BuyerID INTEGER PRIMARY KEY AUTOINCREMENT,
    UserID INTEGER NOT NULL UNIQUE,
    BusinessName TEXT NOT NULL,
    AadhaarPhoto TEXT,
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
);

-- =====================================================
-- 4️⃣ PRODUCE CATEGORY
-- =====================================================
CREATE TABLE ProduceCategory (
    CategoryID INTEGER PRIMARY KEY AUTOINCREMENT,
    CategoryName TEXT UNIQUE NOT NULL
);

-- =====================================================
-- 5️⃣ PRODUCE
-- =====================================================
CREATE TABLE Produce (
    ProduceID INTEGER PRIMARY KEY AUTOINCREMENT,
    FarmerID INTEGER NOT NULL,
    Name TEXT NOT NULL,
    Quantity REAL NOT NULL,
    PricePerUnit REAL NOT NULL,
    CategoryID INTEGER,
    Availability INTEGER DEFAULT 1,
    ImagePath TEXT,         -- ✔ REQUIRED for image
    Description TEXT,       -- (optional)
    Condition TEXT DEFAULT 'Fresh', -- (optional)
    FOREIGN KEY (FarmerID) REFERENCES Farmers(FarmerID),
    FOREIGN KEY (CategoryID) REFERENCES ProduceCategory(CategoryID)
);


CREATE TABLE Machinery (
    MachineryID INTEGER PRIMARY KEY AUTOINCREMENT,
    FarmerID INTEGER NOT NULL,
    Name TEXT NOT NULL,
    Type TEXT,
    RentPrice REAL NOT NULL,
    Availability INTEGER DEFAULT 1,
    Description TEXT,
    ImagePath TEXT,
    FOREIGN KEY (FarmerID) REFERENCES Farmers(FarmerID)
);

-- =====================================================
-- 7️⃣ ORDERS TABLE
-- =====================================================
CREATE TABLE Orders (
    OrderID INTEGER PRIMARY KEY AUTOINCREMENT,
    BuyerID INTEGER NOT NULL,
    ProduceID INTEGER NOT NULL,
    Quantity REAL NOT NULL,
    TotalAmount REAL NOT NULL,
    OrderDate TEXT DEFAULT CURRENT_TIMESTAMP,
    Status TEXT DEFAULT 'Pending',
    FOREIGN KEY (BuyerID) REFERENCES Buyers(BuyerID),
    FOREIGN KEY (ProduceID) REFERENCES Produce(ProduceID)
);

-- =====================================================
-- 8️⃣ RENTALS TABLE (Buyer → Farmer rentals)
-- =====================================================
CREATE TABLE Rentals (
    RentalID INTEGER PRIMARY KEY AUTOINCREMENT,
    BuyerID INTEGER NOT NULL,
    FarmerID INTEGER NOT NULL,
    MachineryID INTEGER NOT NULL,
    Days INTEGER NOT NULL,
    TotalAmount REAL NOT NULL,
    RentDate TEXT DEFAULT CURRENT_TIMESTAMP,
    ReturnDate TEXT,
    Status TEXT DEFAULT 'Requested',
    PaymentStatus TEXT DEFAULT 'Pending',
    FOREIGN KEY (BuyerID) REFERENCES Buyers(BuyerID),
    FOREIGN KEY (FarmerID) REFERENCES Farmers(FarmerID),
    FOREIGN KEY (MachineryID) REFERENCES Machinery(MachineryID)
);


-- =====================================================
-- 9️⃣ TRANSACTIONS
-- =====================================================
CREATE TABLE Transactions (
    TransactionID INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderID INTEGER,
    RentalID INTEGER,
    Amount REAL NOT NULL,
    TransactionDate TEXT DEFAULT CURRENT_TIMESTAMP,
    Status TEXT DEFAULT 'Completed',
    FOREIGN KEY (OrderID) REFERENCES Orders(OrderID),
    FOREIGN KEY (RentalID) REFERENCES Rentals(RentalID)
);

-- =====================================================
-- 🔟 PAYMENTS
-- =====================================================
CREATE TABLE Payments (
    PaymentID INTEGER PRIMARY KEY AUTOINCREMENT,
    TransactionID INTEGER NOT NULL,
    PaymentMethod TEXT,
    PaymentStatus TEXT DEFAULT 'Success',
    PaymentDate TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (TransactionID) REFERENCES Transactions(TransactionID)
);

-- =====================================================
-- 1️⃣1️⃣ FEEDBACK
-- =====================================================
CREATE TABLE Feedback (
    FeedbackID INTEGER PRIMARY KEY AUTOINCREMENT,
    FromUserID INTEGER NOT NULL,
    ToUserID INTEGER NOT NULL,
    Rating INTEGER NOT NULL,
    Comment TEXT,
    FeedbackDate TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (FromUserID) REFERENCES Users(UserID),
    FOREIGN KEY (ToUserID) REFERENCES Users(UserID)
);

-- =====================================================
-- 1️⃣2️⃣ DELIVERY PARTNERS
-- =====================================================
CREATE TABLE DeliveryPartners (
    PartnerID INTEGER PRIMARY KEY AUTOINCREMENT,
    FarmerID INTEGER NOT NULL,
    Name TEXT NOT NULL,
    Email TEXT NOT NULL,
    Phone TEXT,
    WhatsAppNumber TEXT,
    VehicleType TEXT,
    Active INTEGER DEFAULT 1,
    FOREIGN KEY (FarmerID) REFERENCES Farmers(FarmerID)
);

-- =====================================================
-- 1️⃣3️⃣ ⭐ MACHINERY RENT REQUESTS (Farmer → Farmer)
-- =====================================================

