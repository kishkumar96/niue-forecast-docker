#!/usr/bin/perl
use strict;
use warnings;

# --- parsing arguments
my %flags = map { $_ => "FALSE" } qw(
  esmf tim jac mpi f95 dos unx cry sgi imp cvi adc coh met ncf mv4
);

while ($ARGV[0] =~ /^-/) {
  my $arg = shift @ARGV;
  $flags{esmf} = "TRUE" if $arg =~ /-esmf/;
  $flags{tim}  = "TRUE" if $arg =~ /-timg/;
  $flags{jac}  = "TRUE" if $arg =~ /-jac/;
  $flags{mpi}  = "TRUE" if $arg =~ /-mpi/;
  $flags{f95}  = "TRUE" if $arg =~ /-f95/;
  $flags{dos}  = "TRUE" if $arg =~ /-dos/;
  $flags{unx}  = "TRUE" if $arg =~ /-unix/;
  $flags{cry}  = "TRUE" if $arg =~ /-cray/;
  $flags{sgi}  = "TRUE" if $arg =~ /-sgi/;
  $flags{imp}  = "TRUE" if $arg =~ /-impi/;
  $flags{cvi}  = "TRUE" if $arg =~ /-cvis/;
  $flags{adc}  = "TRUE" if $arg =~ /-adcirc/;
  $flags{coh}  = "TRUE" if $arg =~ /-coh/;
  $flags{met}  = "TRUE" if $arg =~ /-metis/;
  $flags{ncf}  = "TRUE" if $arg =~ /-netcdf/;
  $flags{mv4}  = "TRUE" if $arg =~ /-matl4/;
}

# --- trap unsupported switch combinations
die "$0: -esmf and -adcirc is not supported.\n" if $flags{esmf} eq "TRUE" && $flags{adc} eq "TRUE";
die "$0: -esmf and -metis is not supported.\n"  if $flags{esmf} eq "TRUE" && $flags{met} eq "TRUE";

# --- make a list of all files
my @files;
foreach (@ARGV) {
  push @files, glob($_);
}

# --- process each file
foreach my $file (@files) {
  next unless $file =~ /\.ftn/;

  # --- set output file name
  my ($tempf) = $file =~ /^(.*)\.ftn/;
  my $ext = ($file =~ /ftn90/) ? ($flags{unx} eq "TRUE" ? "f90" : "f90") : ($flags{unx} eq "TRUE" ? "f" : "for");
  my $outfile = "$tempf.$ext";

  if (!-e $outfile || -M $file < -M $outfile) {
    open(my $in, "<", $file) or die "Can't open $file: $!";
    open(my $out, ">", $outfile) or die "Can't write to $outfile: $!";

    while (my $line = <$in>) {
      my $newline = $line;

      $newline =~ s/^!ESMF// if $flags{esmf} eq "TRUE";
      $newline =~ s/^!!ESMF// if $flags{esmf} ne "TRUE";

      $newline =~ s/^!TIMG// if $flags{tim} eq "TRUE";
      $newline =~ s/^!JAC//  if $flags{jac} eq "TRUE";
      $newline =~ s/^!WFR//  if $flags{jac} ne "TRUE";

      $newline =~ s/^!MPI//  if $flags{mpi} eq "TRUE";
      $newline =~ s/^!F95//  if $flags{f95} eq "TRUE";
      $newline =~ s/^!DOS//  if $flags{dos} eq "TRUE";
      $newline =~ s/^!UNIX// if $flags{unx} eq "TRUE";
      $newline =~ s/^!\/Cray// if $flags{cry} eq "TRUE";
      $newline =~ s/^!\/SGI// if $flags{sgi} eq "TRUE";
      $newline =~ s/^!\/impi// if $flags{imp} eq "TRUE";
      $newline =~ s/^!CVIS// if $flags{cvi} eq "TRUE";

      $newline =~ s/^!ADC// if $flags{adc} eq "TRUE";
      $newline =~ s/^!NADC// if $flags{adc} eq "FALSE";

      $newline =~ s/^!COH// if $flags{coh} eq "TRUE";
      $newline =~ s/^!NCOH// if $flags{coh} eq "FALSE";

      $newline =~ s/^!METIS// if $flags{met} eq "TRUE";
      $newline =~ s/^!NCF// if $flags{ncf} eq "TRUE";
      $newline =~ s/^!NNCF// if $flags{ncf} eq "FALSE";

      $newline =~ s/^!MatL4// if $flags{mv4} eq "TRUE";
      $newline =~ s/^!MatL5// if $flags{mv4} eq "FALSE";

      print $out $newline;
    }

    close($in);
    close($out);
  }
}
