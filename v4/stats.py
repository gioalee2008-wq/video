import csv,collections,glob
for file in glob.glob('V4/qa/*.csv'):
 rows=list(csv.DictReader(open(file)))
 print(file,len(rows),[(k,min(float(r[k]) for r in rows),max(float(r[k]) for r in rows)) for k in ('clearance','top','minZ','post_gap') if rows[0][k]],collections.Counter(r['hits'] for r in rows),collections.Counter(r['handCheck'] for r in rows))
 if 'lane' in file:
  for r in rows[::18]:print(r['frame'],r['footL'],r['footR'],r['eyeX'],r['eyeY'])
