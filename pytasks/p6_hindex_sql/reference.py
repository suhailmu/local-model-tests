def author_stats_sql():
    return """
WITH c AS (SELECT cited_id pid, COUNT(DISTINCT citing_id) n FROM citations WHERE citing_id<>cited_id GROUP BY cited_id),
m AS (SELECT paper_id, MAX(position) mp, COUNT(*) k FROM authorship GROUP BY paper_id),
x AS (SELECT a.author_id aid, p.id pid, p.title, p.pub_date, COALESCE(c.n,0) n, (m.k>=2 AND a.position=m.mp) la,
 ROW_NUMBER() OVER (PARTITION BY a.author_id ORDER BY COALESCE(c.n,0) DESC, p.id) rk,
 ROW_NUMBER() OVER (PARTITION BY a.author_id ORDER BY p.pub_date DESC, p.id DESC) rd
 FROM authorship a JOIN papers p ON p.id=a.paper_id JOIN m ON m.paper_id=p.id LEFT JOIN c ON c.pid=p.id)
SELECT u.name, COUNT(*) n_papers, SUM(x.n>=x.rk) h_index, SUM(la) n_last_author, MAX(CASE WHEN rd=1 THEN title END) latest_title
FROM x JOIN authors u ON u.id=x.aid GROUP BY u.id HAVING COUNT(*)>=3 ORDER BY h_index DESC, n_papers DESC, u.name"""
