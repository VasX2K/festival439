-- Список программы с JOIN, фильтрацией и сортировкой.
SELECT s.id, e.title, f.name AS festival, v.name AS venue, s.start, s.end, s.status
FROM slots s JOIN events e ON e.id=s.event_id
JOIN festivals f ON f.id=e.festival_id JOIN venues v ON v.id=s.venue_id
WHERE s.status='ACTIVE' ORDER BY s.start LIMIT 10 OFFSET 0;
-- Число мероприятий по площадкам, включая пустые площадки.
SELECT v.name, COUNT(s.id) AS total FROM venues v
LEFT JOIN slots s ON s.venue_id=v.id GROUP BY v.id ORDER BY total DESC;
-- Статистика по статусам и общая вместимость.
SELECT status, COUNT(*) AS total FROM slots GROUP BY status;
SELECT SUM(capacity), AVG(capacity), MIN(capacity), MAX(capacity) FROM venues;
-- Поиск свободной площадки: параметры передаются через sqlite3, а не форматирование строк.
SELECT * FROM venues v WHERE NOT EXISTS (
  SELECT 1 FROM slots s WHERE s.venue_id=v.id AND s.status='ACTIVE'
  AND s.start < :end AND s.end > :start
) ORDER BY v.capacity;
