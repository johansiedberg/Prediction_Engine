from django.db import migrations


EN_TO_SV = {
    'Albania': 'Albanien',
    'Andorra': 'Andorra',
    'Armenia': 'Armenien',
    'Austria': 'Österrike',
    'Azerbaijan': 'Azerbajdzjan',
    'Belarus': 'Belarus',
    'Belgium': 'Belgien',
    'Bosnia and Herzegovina': 'Bosnien och Hercegovina',
    'Bulgaria': 'Bulgarien',
    'Croatia': 'Kroatien',
    'Cyprus': 'Cypern',
    'Czech Republic': 'Tjeckien',
    'Denmark': 'Danmark',
    'England': 'England',
    'Estonia': 'Estland',
    'Faroe Islands': 'Färöarna',
    'Finland': 'Finland',
    'France': 'Frankrike',
    'Georgia': 'Georgien',
    'Germany': 'Tyskland',
    'Gibraltar': 'Gibraltar',
    'Greece': 'Grekland',
    'Hungary': 'Ungern',
    'Iceland': 'Island',
    'Israel': 'Israel',
    'Italy': 'Italien',
    'Kazakhstan': 'Kazakstan',
    'Kosovo': 'Kosovo',
    'Latvia': 'Lettland',
    'Liechtenstein': 'Liechtenstein',
    'Lithuania': 'Litauen',
    'Luxembourg': 'Luxemburg',
    'Malta': 'Malta',
    'Moldova': 'Moldavien',
    'Montenegro': 'Montenegro',
    'Netherlands': 'Nederländerna',
    'North Macedonia': 'Nordmakedonien',
    'Northern Ireland': 'Nordirland',
    'Norway': 'Norge',
    'Poland': 'Polen',
    'Portugal': 'Portugal',
    'Republic of Ireland': 'Irland',
    'Romania': 'Rumänien',
    'San Marino': 'San Marino',
    'Scotland': 'Skottland',
    'Serbia': 'Serbien',
    'Slovakia': 'Slovakien',
    'Slovenia': 'Slovenien',
    'Spain': 'Spanien',
    'Sweden': 'Sverige',
    'Switzerland': 'Schweiz',
    'Turkey': 'Turkiet',
    'Ukraine': 'Ukraina',
    'Wales': 'Wales',
}


def translate_euro2028_teams(apps, schema_editor):
    Tournament = apps.get_model('tournament', 'Tournament')
    Team = apps.get_model('tournament', 'Team')
    Match = apps.get_model('tournament', 'Match')
    MatchPrediction = apps.get_model('tournament', 'MatchPrediction')

    tournaments = Tournament.objects.filter(name__icontains='Euro 2028')
    for t in tournaments:
        for team in Team.objects.filter(tournament=t):
            changed = False
            if team.name in EN_TO_SV and EN_TO_SV[team.name] != team.name:
                team.name = EN_TO_SV[team.name]
                changed = True
            if team.name == 'Israel' and team.code != 'il':
                team.code = 'il'
                changed = True
            if changed:
                team.save()

        for match in Match.objects.filter(tournament=t):
            changed = False
            if match.home_team in EN_TO_SV and EN_TO_SV[match.home_team] != match.home_team:
                match.home_team = EN_TO_SV[match.home_team]
                changed = True
            if match.away_team in EN_TO_SV and EN_TO_SV[match.away_team] != match.away_team:
                match.away_team = EN_TO_SV[match.away_team]
                changed = True
            if isinstance(match.box_score_data, dict):
                pw = match.box_score_data.get('penalty_winner')
                if pw in EN_TO_SV and EN_TO_SV[pw] != pw:
                    match.box_score_data['penalty_winner'] = EN_TO_SV[pw]
                    changed = True
            if changed:
                match.save()

        for pred in MatchPrediction.objects.filter(match__tournament=t):
            if pred.penalty_winner in EN_TO_SV and EN_TO_SV[pred.penalty_winner] != pred.penalty_winner:
                pred.penalty_winner = EN_TO_SV[pred.penalty_winner]
                pred.save(update_fields=['penalty_winner'])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('tournament', '0068_scannedtournament_survey_start_date'),
    ]

    operations = [
        migrations.RunPython(translate_euro2028_teams, noop_reverse),
    ]
