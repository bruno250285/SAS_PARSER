data test; 
set sashelp.class; 
run;

proc sql;
select *
from sashelp.class;
quit;
