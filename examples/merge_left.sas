data out;
  merge a(in = a rename=(id=key)) b(in = b rename=(id=key));
  by key;
  if a;
run;

data output.tabel;
  set out;
run;

data work.out; 
  set work.out;
run;

data output.tabel1;
  set work.out;
  test = 1;
run;

data output.tabel2;
  set output.tabel1;
run;