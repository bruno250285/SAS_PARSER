data korbestand(drop=ant I);
  set bestand;
  if year(start)=year(slut-1) then output;
  if year(slut-1)>year(start) then do;
    ant=year(slut-1)-year(start)+1;
    sluth=slut;
    do I=1 to ant;
      aar=year(start);
      if I=ant then slut=sluth;
      else slut=input('01jan'!!left(aar+1),date9.);
      arbtot=tot*(slut-start)/
             (intnx('year',start,1)-intnx('year',start,0));
      prmtot=infoprm*(slut-start)/
             (intnx('year',start,1)-intnx('year',start,0));
      output;
      start=input('01jan'!!left(aar+1),date9.);
    end;
  end;
run;