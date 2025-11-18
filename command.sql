SELECT SUM(flight.price) AS total_sum FROM flight JOIN ticket ON ticket.flight_id = flight.id JOIN passenger ON passenger.id = ticket.passenger_id WHERE ticket.passenger_id = 1;
