#!/usr/bin/perl -w
use FileHandle;
use strict;
use CGI;
use Net::FTP;
use Cwd;
use DBI;
#use XML::Simple ;
use JSON::PP;
use LWP::UserAgent;
use HTTP::Request;

my %configparams;
my $configFile = "E:\\IrTrackingSmart\\Configuration_file\\spicsdbdetails.xml";
my $query = new CGI;
my $spr = $query->param('ir') ;

my $title= "Multiple Ir Status";
&readConfigFile;
my $SPICSWEBSERVICE=$configparams{"WEBSERVICE"};

my @assigned;
my @assignedto;
my @string;
my $slno=1;
my $status;
my $ir;


#my $message = '<?xml version="1.0" encoding="utf-8"?>
#<soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
#   <soap:Body>
#    <Fn_IRTracking_ConfigData xmlns="http://tempuri.org/">
#         <StrIRNumber>';
#$message = $message.$spr.'</StrIRNumber>
#<Stroption>1</Stroption>
#    </Fn_IRTracking_ConfigData>
#   </soap:Body>
#</soap:Envelope>';
#my $val=  "$SPICSWEBSERVICE".'?op=Fn_IRTracking_ConfigData';
#Start of Kunal
#my $val=  'URL';
#my $userAgent = LWP::UserAgent->new(
#                                ssl_opts => { verify_hostname => 0,
#								SSL_verify_mode =>'SSL_VERIFY_NONE'}
#								);
#my $request = HTTP::Request->new(POST => "$val");	
#$request->content($message);
#$request->content_type("text/xml; charset=utf-8");
#my $response = $userAgent->request($request);
#my $data1;
#my  $tableSData;
#my $xml_P;
#my @irData = split(/,/, "$spr");


my @irData = split(/,/, $spr);

my $message = encode_json({
    irNumbers => \@irData,
    option    => 1
});

my $userAgent = LWP::UserAgent->new(
    timeout => 30
);

my $request = HTTP::Request->new(
    POST => $val;
);

$request->header(
    'Content-Type' => 'application/json'
);

$request->header(
    'Accept' => 'application/json'
);

$request->content($message);

my $response = $userAgent->request($request);

#End of Kunal


#Start of Kunal
#if($response->code == 200) {
#         $data1 = $response->content;
#        $xml_P = XMLin($data1,forcearray=>['Table']);
#
#}


my $json_P;

if ($response->code == 200) {

    $data1 = $response->content;

    $json_P = decode_json($data1);

}
else {

    die "API request failed: "
        . $response->status_line;

}

#End of Kunal

print $query->header( "text/html" ),$query->start_html( -title=> $title );
print"<body class=\"body-bg\"><LINK HREF=\"Styles2_main.css\" type=\"text/css\" rel=\"stylesheet\">";
print "<link rel=\"stylesheet\" href=\"..\/..\/..\/assets\/css\/bootstrap.min.css\">";
print "<link rel=\"stylesheet\" href=\"..\/..\/..\/assets\/css\/styles.css\">";
print "<link rel=\"stylesheet\" href=\"..\/..\/..\/assets\/css\/responsive.css\">";
print "<body class=\"body-bg\">";
print "<div class=\"main-content-inner\">";
print "<div class=\"row\">";
print "<div class=\"col-lg-12 col-ml-12\">";
print "<div class=\"row\">";
print "<!-- Textual inputs start -->";
print "<div class=\"col-0\" mt-5><\/div>";
print "<div class=\"col-12 mt-5\">";
print "<div class=\"card\">";
print "<div class=\"card-body\">";
print "<h4 class=\"header-title\">$title<\/h4>";
print "<div class=\"card\">";
print "<div class=\"card-body\">";
print "<div class=\"single-table\">";
print "<div class=\"table-responsive\">";
print "<table class=\"table table-bordered text-center\">";
print "<thead class=\"text-uppercase bg-primary\">";
print "<tr class=\"text-white\">";
print "<th scope=\"col\">Serial Number<\/th>";
print "<th scope=\"col\">Ir Number<\/th>";
print "<th scope=\"col\">Promotion Number<\/th>";
print "<th scope=\"col\">Module<\/th>";
print "<th scope=\"col\">Current Status<\/th>";
print "<th scope=\"col\">Last Updated Date<\/th>";
print "<\/tr>";
print "<\/thead>";
print "<tbody>";

#Start of Kunal
#foreach (@irData)
#  {
#      my $irNumber=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'IR_NUMBER'};
#      my $promoNumber=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'PROMO_NO'};
#      my $status=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'STATUS_DESC'};
#	   my $lastupdated=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'MAKERDATE'};
#      my $loggedby=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'LOGGED_BY'};
#      my $module=$xml_P->{'soap:Body'}->{'Fn_IRTracking_ConfigDataResponse'}->{'Fn_IRTracking_ConfigDataResult'}->{'diffgr:diffgram'}->{'NewDataSet'}->{'Table'}[$slno-1]->{'MODULE'};
#$lastupdated = substr ($lastupdated,0,10);  
##if($promoNumber == 0){$promoNumber = "New Promotion"};    
##	 push (@string, "<tr align=center><th scope=\"row\">$slno</th><td>$irNumber</td><td>$promoNumber</td><td>$module</td><td>$status</td><td>$lastupdated</td></tr>");
#if($promoNumber =~ /^[A-Z][0-9][0-9][0-9][0-9][0-9]$/)
#	{
#	push (@string, "<tr align=center><th scope=\"row\">$slno</th><td>$irNumber</td><td>$promoNumber</td><td>$module</td><td>$status</td><td>$lastupdated</td></tr>");
#	}
#	else 
#	{
#		push (@string, "<tr align=center><th scope=\"row\">$slno</th><td>$irNumber</td><td>New Promotion</td><td>$module</td><td>$status</td><td>$lastupdated</td></tr>");
#	}    
#	 $slno+=1;
#    }

my @string;
my $slno = 1;
foreach my $record (@{$records}) {
    my $irNumber    = $record->{"irNumber"};
    my $promoNumber = $record->{"promoNumber"};
    my $status      = $record->{"statusDesc"};
    my $lastupdated = $record->{"makerDate"};
    my $loggedby    = $record->{"loggedBy"};
    my $module      = $record->{"module"};
    $lastupdated = substr($lastupdated, 0, 10);
    if ($promoNumber =~ /^[A-Z][0-9][0-9][0-9][0-9][0-9]$/) {
        push(@string,
            "<tr align=center>
                <th scope=\"row\">$slno</th>
                <td>$irNumber</td>
                <td>$promoNumber</td>
                <td>$module</td>
                <td>$status</td>
                <td>$lastupdated</td>
            </tr>"
        );
    }
    else {
        push(@string,
            "<tr align=center>
                <th scope=\"row\">$slno</th>
                <td>$irNumber</td>
                <td>New Promotion</td>
                <td>$module</td>
                <td>$status</td>
                <td>$lastupdated</td>
            </tr>"
        );
    }
    $slno++;
}


#End of Kunal

print "<\/tbody>";
print "@string<\/table>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
open (FILE,">outfile.txt") or die " Unable to open file for writing\n";
print FILE @string;
close FILE;
sub readConfigFile()
  {
      if ( -r "$configFile" )
          {
            my $promoterconfig = XMLin("$configFile") ;
            foreach my $key ( keys %{$promoterconfig} )
              {
                $configparams{$key} = $promoterconfig->{$key} ;
  #              print "$key   : $configparams{$key}\n";
              }
          }
        else
          {
            print "Unable to open $configFile file \n" ;
            exit ;
          }
    }
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print "<\/div>";
print"</center></body></html>";
