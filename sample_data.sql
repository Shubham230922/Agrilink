-- Insert sample Farmers
INSERT INTO Users (Name, Email, Phone, Address, Password, Role)
VALUES 
('Ramesh Patil', 'ramesh@example.com', '9998887771', 'Nashik, Maharashtra', '1234', 'Farmer'),
('Suresh Kale', 'suresh@example.com', '9998887772', 'Pune, Maharashtra', '1234', 'Farmer');

-- Insert sample Buyers
INSERT INTO Users (Name, Email, Phone, Address, Password, Role)
VALUES 
('Mahesh Deshmukh', 'mahesh@example.com', '9998887773', 'Mumbai, Maharashtra', '1234', 'Buyer'),
('Neha Joshi', 'neha@example.com', '9998887774', 'Aurangabad, Maharashtra', '1234', 'Buyer');

-- Insert sample Produce (linked to Farmers)
INSERT INTO Produce (UserID, Name, Quantity, PricePerUnit, Category, Availability)
VALUES
(1, 'Tomatoes', 500, 20, 'Vegetables', 1),
(1, 'Wheat', 1000, 30, 'Grains', 1),
(2, 'Onions', 800, 25, 'Vegetables', 1),
(2, 'Rice', 700, 35, 'Grains', 1);

-- Insert sample Equipment (for Rent)
INSERT INTO Equipment (UserID, Name, Type, RentPrice, Availability)
VALUES
(1, 'Tractor', 'Vehicle', 1500, 1),
(2, 'Plough', 'Tool', 500, 1);
