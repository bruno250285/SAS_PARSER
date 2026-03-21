data output.class;
    set sashelp.class (keep=name sex);
    drop sex;
run; 
