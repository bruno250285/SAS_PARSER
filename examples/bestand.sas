data bestand(rename=(db07_kode=db07 policenr=polnr));

set erhverv.arbskade(keep=aar orgkd arbkon prmtot geografi

                           policenr arbtot arbprd arbkqr arbkon

                           dsekode okkode dsekode

                           tot infoprm start slut db07_kode litra);

if orgkd in ('O' 'J') then if aar>=2003;

if orgkd='N' & aar<=2004 then delete;

run;

data bestand2;
set erhverv arbskade(keep=aar orgkd arbkon prmtot geografi policenr arbtot arbprd arbkqr arbkon dsekode okkode dsekode tot infoprm start slut db07_kode litra);
if orgkd in ('O' 'J') then if aar>=2003;
if orgkd='N' & aar<=2004 then delete;
run;