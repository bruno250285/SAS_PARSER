data klasse_out;
	set klasse;
	by Sex;
	retain tjek;
 
	if first.sex or first.name then tjek + 1;
	run;